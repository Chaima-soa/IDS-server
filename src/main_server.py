#!/usr/bin/env python3
# src/main_server.py - NIDS SERVER MASTER (compatible avec ton collector et config)
import threading
import yaml
import os
from collector import start_agent_server
from dashboard import start_dashboard_server  # si tu as cette fonction, sinon je t'en donne une
from nids_engine import start_nids

# Chargement de ton config.yaml
config_path = os.path.join(os.path.dirname(__file__), "../config/server_config.yaml")
with open(config_path, "r") as f:
    config = yaml.safe_load(f)

SERVER_IP = config["server"]["host"]
AGENT_PORT = config["server"]["agent_port"]
DASHBOARD_PORT = config["server"]["web_port"]
INTERFACE = config["network"]["interface"]

print("🚀 NIDS-SERVER FINAL DÉMARRÉ 🚀")
print(f"🔐 Collecteur Agent → port {AGENT_PORT}")
print(f"📊 Dashboard → http://{SERVER_IP}:{DASHBOARD_PORT}")
print(f"🌐 NIDS réseau actif sur {INTERFACE}\n")

# Lancer le collecteur agent (ton code exact)
thread_agent = threading.Thread(target=start_agent_server, daemon=True)
thread_agent.start()

# Lancer le dashboard (ajuste si tu as une autre fonction)
thread_dashboard = threading.Thread(target=start_dashboard_server, daemon=True)
thread_dashboard.start()

# Lancer le NIDS réseau (si le NIDS n'arrive pas à démarrer, on garde le serveur actif)
started = start_nids()
if started is False:
    print("⚠️ Le module NIDS n'a pas démarré (permission raw socket). Le dashboard et le collecteur restent actifs.")
    try:
        # Bloquer le thread principal pour que les threads daemon restent en vie
        threading.Event().wait()
    except KeyboardInterrupt:
        print("Arrêt demandé par l'utilisateur. Fermeture...")