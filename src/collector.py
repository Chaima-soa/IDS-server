#!/usr/bin/env python3
# src/collector.py - Serveur TCP sécurisé pour recevoir les données de l'agent
import socket
import json
from datetime import datetime
from database import save_agent_data, save_alert

SECRET_KEY = "SuperSecretNIDS2025"
clients_data = {}  # Stockage des données reçues des agents (pour le dashboard live)

def start_agent_server(host="0.0.0.0", port=5000):
    """Démarre le serveur TCP pour recevoir les données des agents"""
    server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server_socket.bind((host, port))
    server_socket.listen(5)
    print(f"Collecteur agent → écoute sur port {port}")
    
    while True:
        conn, addr = server_socket.accept()
        data = conn.recv(4096).decode()
        
        try:
            payload = json.loads(data)
            
            # Vérification authentification par clé secrète
            if payload.get("auth") == SECRET_KEY:
                agent_data = payload["data"]
                agent_ip = addr[0]
                
                # Stockage temporaire pour le dashboard live
                clients_data[agent_ip] = agent_data
                
                # 📊 SAUVEGARDE DANS LA BASE DE DONNÉES
                save_agent_data(
                    agent_ip=agent_ip,
                    cpu=agent_data.get("cpu_percent", 0),
                    ram=agent_data.get("memory_percent", 0),
                    processes=agent_data.get("process_count", 0),
                    anomaly_score=agent_data.get("anomaly_score", 0.0)
                )
                
                # 🚨 SAUVEGARDE DES ATTAQUES DÉTECTÉES PAR L'AGENT
                detected_attacks = agent_data.get("detected_attacks", [])
                for attack in detected_attacks:
                    attack_type = attack.get("type", "UNKNOWN")
                    source = attack.get("source", agent_ip)
                    details = attack.get("details", "")
                    severity = attack.get("severity", "MEDIUM")
                    
                    # Ajout de la sévérité dans les détails
                    full_details = f"[{severity}] {details}"
                    if "process" in attack:
                        full_details += f" - Process: {attack['process']}"
                    if "pid" in attack:
                        full_details += f" (PID: {attack['pid']})"
                    
                    save_alert(
                        alert_type=f"AGENT_{attack_type}",
                        source_ip=source,
                        details=full_details
                    )
                    
                    print(f"🚨 ATTAQUE AGENT: {attack_type} depuis {source} - {details}")
                
                # Affichage console
                cpu = agent_data.get("cpu_percent", 0)
                anomaly = agent_data.get("anomaly_score", 0)
                attack_count = len(detected_attacks)
                
                status = "📡"
                if anomaly > 30:
                    status = "⚠️ "
                if attack_count > 0:
                    status = "🚨"
                
                print(f"{status} Agent {agent_ip} → CPU: {cpu}% | Anomalie: {anomaly} | Attaques: {attack_count}")
                
            else:
                print(f"⛔ Faux agent rejeté depuis {addr[0]}")
                
        except Exception as e:
            print(f"❌ Erreur de parsing depuis {addr[0]} : {e}")
        
        conn.close()