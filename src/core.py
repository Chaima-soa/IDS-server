import os
import yaml
import time
from scapy.all import sniff, TCP, IP, ICMP

# ================== LOAD CONFIG ===================
config_path = os.path.join(os.path.dirname(__file__), "../config/config.yaml")
config_path = os.path.abspath(config_path)

with open(config_path, "r", encoding="utf-8") as f:
    config = yaml.safe_load(f)

network_cfg = config["network"]
detection_cfg = config["detection"]

INTERFACE = network_cfg["interface"]
PORT_SCAN_THRESHOLD = detection_cfg["port_scan_threshold"]
ICMP_FLOOD_THRESHOLD = detection_cfg["icmp_flood_threshold"]
XMAS_ENABLED = detection_cfg["xmas_scan"]
LAND_ENABLED = detection_cfg["land_attack"]

# ================== LOGGING ===================
os.makedirs(os.path.join(os.path.dirname(__file__), "../logs"), exist_ok=True)
LOG_FILE = os.path.join(os.path.dirname(__file__), "../logs/alerts.log")

def log_alert(msg):
    print(msg)
    with open(LOG_FILE, "a") as log:
        log.write(f"{time.ctime()} - {msg}\n")

# ================== DETECTION STATE ===================
connection_tracker = {}   # source_ip -> {ports, timestamp}
icmp_tracker = {}         # source_ip -> [timestamps]


# ================== DETECTION RULES ===================
def detect_port_scan(pkt):
    if TCP in pkt and pkt.haslayer(IP):
        src = pkt[IP].src
        dport = pkt[TCP].dport
        now = time.time()

        if src not in connection_tracker:
            connection_tracker[src] = {"ports": set(), "start": now}

        tracker = connection_tracker[src]
        tracker["ports"].add(dport)

        # Reset chaque 5 sec
        if now - tracker["start"] > 5:
            tracker["ports"] = {dport}
            tracker["start"] = now

        if len(tracker["ports"]) >= PORT_SCAN_THRESHOLD:
            log_alert(f"[ALERTE] Port Scan détecté depuis {src} !")
            tracker["ports"].clear()


def detect_icmp_flood(pkt):
    if ICMP in pkt and pkt.haslayer(IP):
        src = pkt[IP].src
        now = time.time()

        if src not in icmp_tracker:
            icmp_tracker[src] = []

        icmp_tracker[src].append(now)

        # Garder uniquement 3 sec de trafic
        icmp_tracker[src] = [t for t in icmp_tracker[src] if now - t <= 3]

        if len(icmp_tracker[src]) >= ICMP_FLOOD_THRESHOLD:
            log_alert(f"[ALERTE] ICMP Flood depuis {src} !")
            icmp_tracker[src].clear()


def detect_xmas_scan(pkt):
    if XMAS_ENABLED and TCP in pkt:
        tcp = pkt[TCP]
        if tcp.flags == 0x29:  # FIN + PSH + URG
            src = pkt[IP].src
            log_alert(f"[ALERTE] Xmas Scan détecté depuis {src} !")


def detect_land_attack(pkt):
    if LAND_ENABLED and IP in pkt:
        ip = pkt[IP]
        if ip.src == ip.dst:
            log_alert(f"[ALERTE] LAND Attack détectée depuis {ip.src} !")


# ================== CALLBACK PACKETS ===================
def handle_packet(pkt):
    try:
        detect_port_scan(pkt)
        detect_icmp_flood(pkt)
        detect_xmas_scan(pkt)
        detect_land_attack(pkt)
    except Exception as e:
        print(f"Erreur : {e}")


# ================== START SNIFF ===================
print(f"🚀 NIDS démarré sur interface: {INTERFACE}")
print(f"📌 Logs → {LOG_FILE}")

sniff(iface=INTERFACE, store=False, prn=handle_packet)
