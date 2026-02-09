#!/usr/bin/env python3
# src/nids_engine.py - NIDS Engine (SERVER)

from scapy.all import sniff, IP, TCP, ICMP
from collections import defaultdict
from database import save_alert
import time
import yaml
import logging
import os
import numpy as np

# =========================
# Chargement de la config
# =========================
BASE_DIR = os.path.dirname(__file__)
config_path = os.path.join(BASE_DIR, "../config/server_config.yaml")

if os.path.exists(config_path):
    with open(config_path, "r") as f:
        config = yaml.safe_load(f)

    INTERFACE = config["network"]["interface"]
    PORT_SCAN_THRESHOLD = config["detection"]["port_scan_threshold"]
    ICMP_FLOOD_THRESHOLD = config["detection"]["icmp_flood_threshold"]
    XMAS_ENABLED = config["detection"]["xmas_scan"]
    LAND_ENABLED = config["detection"]["land_attack"]
    # ML settings (optionnel)
    ML_ENABLED = config.get("ml", {}).get("enabled", False)
    ML_MODEL_PATH = os.path.join(BASE_DIR, config.get("ml", {}).get("model_path", "../models/model.pkl"))
    ML_THRESHOLD = float(config.get("ml", {}).get("threshold", 0.5))
else:
    print("⚠️ Config non trouvée – valeurs par défaut utilisées")
    INTERFACE = "eth0"
    PORT_SCAN_THRESHOLD = 15
    ICMP_FLOOD_THRESHOLD = 60
    XMAS_ENABLED = True
    LAND_ENABLED = True

# =========================
# Logging
# =========================
LOG_DIR = os.path.join(BASE_DIR, "../logs")
os.makedirs(LOG_DIR, exist_ok=True)

# Try to use file logging; fall back to console logging on permission errors
log_file = os.path.join(LOG_DIR, "alerts.log")
try:
    # ensure we can open or create the file
    with open(log_file, "a"):
        pass
    logging.basicConfig(
        filename=log_file,
        level=logging.WARNING,
        format="%(asctime)s - %(message)s"
    )
except PermissionError:
    print(f"⚠️ Permission denied for log file {log_file}. Falling back to console logging.")
    print(f"Suggestion: run: sudo chown -R {os.getlogin()}:{os.getlogin()} {os.path.dirname(log_file)}")
    logging.basicConfig(
        level=logging.WARNING,
        format="%(asctime)s - %(message)s"
    )

# =========================
# États de détection
# =========================
syn_tracker = defaultdict(set)      # pour port scan
icmp_times = defaultdict(list)      # pour ICMP flood
last_cleanup = time.time()

# =========================
# Fonction alerte
# =========================
def alert(msg):
    print(f"\033[91m[ALERTE] {msg}\033[0m")
    logging.warning(msg)

# =========================
# Callback Scapy
# =========================
def packet_callback(pkt):
    global last_cleanup
    # ML inference (optional)
    try:
        if ML_ENABLED and os.path.exists(ML_MODEL_PATH):
            ml_result = ml_detect(pkt)
            if ml_result is not None:
                prob = ml_result
                if prob >= ML_THRESHOLD:
                    alert(f"ML_DETECTION ({prob:.2f}) depuis {pkt[IP].src}")
                    save_alert("ML_DETECTION", pkt[IP].src, f"prob={prob:.3f}")
    except Exception as e:
        # don't crash packet processing
        logging.exception("Erreur ML inference: %s", e)

    # Nettoyage périodique
    if time.time() - last_cleanup > 5:
        syn_tracker.clear()
        last_cleanup = time.time()

    if not pkt.haslayer(IP):
        return

    src = pkt[IP].src
    dst = pkt[IP].dst

    # -------- LAND ATTACK --------
    if LAND_ENABLED and src == dst:
        alert(f"LAND ATTACK depuis {src}")
        save_alert("LAND_ATTACK", src, f"Destination = {dst}")

    # -------- TCP --------
    if pkt.haslayer(TCP):
        tcp = pkt[TCP]
        flags = str(tcp.flags)

        # XMAS SCAN
        if XMAS_ENABLED and flags == "FPU":
            alert(f"XMAS SCAN depuis {src}")
            save_alert("XMAS_SCAN", src, "Flags TCP = FPU")

        # PORT SCAN (SYN)
        if tcp.flags & 0x02:  # SYN
            syn_tracker[src].add(tcp.dport)

            if len(syn_tracker[src]) > PORT_SCAN_THRESHOLD:
                alert(f"PORT SCAN depuis {src} → {len(syn_tracker[src])} ports")
                save_alert(
                    "PORT_SCAN",
                    src,
                    f"{len(syn_tracker[src])} ports scannés"
                )

    # -------- ICMP FLOOD --------
    if pkt.haslayer(ICMP) and pkt[ICMP].type == 8:  # Echo Request
        now = time.time()
        icmp_times[src].append(now)

        # garder seulement les 3 dernières secondes
        icmp_times[src] = [t for t in icmp_times[src] if now - t < 3]

        if len(icmp_times[src]) > ICMP_FLOOD_THRESHOLD:
            alert(f"ICMP FLOOD depuis {src} → {len(icmp_times[src])} pings/3s")
            save_alert(
                "ICMP_FLOOD",
                src,
                f"{len(icmp_times[src])} pings en 3 secondes"
            )

# =========================
# Démarrage NIDS
# =========================
def start_nids():
    print(f"🚨 NIDS Engine démarré sur l’interface {INTERFACE}")
    try:
        sniff(
            iface=INTERFACE,
            prn=packet_callback,
            store=False
        )
    except PermissionError as e:
        print("⚠️ Permission error while opening raw socket for sniffing:", e)
        print("Options:")
        print("  1) Run the server as root with the venv Python: sudo /path/to/venv/bin/python src/main_server.py")
        print("  2) Grant network capabilities to the Python binary (preferred over sudo):")
        print("     sudo setcap 'cap_net_raw,cap_net_admin+eip' $(readlink -f $(which python))")
        print("  3) Run on a network interface where raw sockets are allowed or use pcap backend configured for non-root capture.")
        # Return False to indicate NIDS could not start due to permissions; caller can decide to continue
        return False


# -------------------------
# ML helper
# -------------------------
_ML_MODEL = None


def _import_joblib_load():
    """Import joblib.load lazily and provide a helpful error message if missing."""
    try:
        from joblib import load as _load
        return _load
    except Exception as e:
        # don't raise during import; log useful message and return None
        logging.error("ML disabled: missing dependency 'joblib' (%s). Install with: pip install joblib", e)
        return None

def _load_ml_model():
    global _ML_MODEL
    if _ML_MODEL is None and os.path.exists(ML_MODEL_PATH):
        loader = _import_joblib_load()
        if loader is None:
            return None
        try:
            _ML_MODEL = loader(ML_MODEL_PATH)
        except Exception:
            logging.exception("Impossible de charger le modèle ML")
            _ML_MODEL = None
    return _ML_MODEL


def ml_detect(pkt):
    """Faire une prédiction simple sur le paquet. Retourne la probabilité d'intrusion (0..1) ou None.
    NOTE: pour un usage réel, assurez-vous que les features d'entraînement correspondent à celles extraites ici.
    """
    model = _load_ml_model()
    if model is None:
        return None

    # constructeur de features minimal
    try:
        features = []
        # longueur du packet
        pkt_len = len(pkt)
        features.append(pkt_len)

        # protocole (ICMP=1, TCP=6, UDP=17)
        proto = int(pkt[IP].proto) if pkt.haslayer(IP) else 0
        features.append(proto)

        # ports
        sport = 0
        dport = 0
        if pkt.haslayer('TCP') or pkt.haslayer('UDP'):
            sport = int(getattr(pkt.payload, 'sport', 0) or 0)
            dport = int(getattr(pkt.payload, 'dport', 0) or 0)
        features.extend([sport, dport])

        X = np.array(features, dtype=float).reshape(1, -1)

        # if model expects a different number of features, try to pad or trim
        n_in = getattr(model, 'n_features_in_', None)
        if n_in is not None:
            if X.shape[1] < n_in:
                X = np.pad(X, ((0,0),(0, n_in - X.shape[1])), 'constant')
            elif X.shape[1] > n_in:
                X = X[:, :n_in]

        if hasattr(model, 'predict_proba'):
            prob = model.predict_proba(X)[0]
            # si binaire
            if len(prob) == 2:
                return float(prob[1])
            # else renvoyer max classe
            return float(max(prob))
        else:
            return float(model.predict(X)[0])
    except Exception:
        logging.exception("Erreur extraction features ML")
        return None
