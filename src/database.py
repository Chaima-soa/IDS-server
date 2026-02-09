#!/usr/bin/env python3
# src/database.py - Base de données pour stocker alertes et stats
import sqlite3
from datetime import datetime
import os

DB_PATH = "../logs/nids.db"

def init_db():
    """Crée les tables si elles n'existent pas"""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    
    # Table des alertes réseau
    c.execute('''CREATE TABLE IF NOT EXISTS alerts
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  timestamp TEXT,
                  type TEXT,
                  source_ip TEXT,
                  details TEXT)''')
    
    # Table des données agents
    c.execute('''CREATE TABLE IF NOT EXISTS agent_data
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  timestamp TEXT,
                  agent_ip TEXT,
                  cpu_percent REAL,
                  memory_percent REAL,
                  process_count INTEGER,
                  anomaly_score REAL)''')
    
    # Table statistiques
    c.execute('''CREATE TABLE IF NOT EXISTS stats
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  date TEXT,
                  total_alerts INTEGER,
                  port_scans INTEGER,
                  icmp_floods INTEGER,
                  xmas_scans INTEGER,
                  land_attacks INTEGER)''')
    
    conn.commit()
    conn.close()
    print("✅ Base de données initialisée")

def save_alert(alert_type, source_ip, details=""):
    """Sauvegarde une alerte"""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("INSERT INTO alerts (timestamp, type, source_ip, details) VALUES (?, ?, ?, ?)",
              (datetime.now().isoformat(), alert_type, source_ip, details))
    conn.commit()
    conn.close()

def save_agent_data(agent_ip, cpu, ram, processes, anomaly_score=0.0):
    """Sauvegarde les données agent"""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("INSERT INTO agent_data (timestamp, agent_ip, cpu_percent, memory_percent, process_count, anomaly_score) VALUES (?, ?, ?, ?, ?, ?)",
              (datetime.now().isoformat(), agent_ip, cpu, ram, processes, anomaly_score))
    conn.commit()
    conn.close()

def get_recent_alerts(limit=50):
    """Récupère les dernières alertes"""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT * FROM alerts ORDER BY id DESC LIMIT ?", (limit,))
    alerts = c.fetchall()
    conn.close()
    return alerts

def get_stats_today():
    """Statistiques du jour"""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    today = datetime.now().date().isoformat()
    
    # Compte les alertes par type
    c.execute("SELECT type, COUNT(*) FROM alerts WHERE DATE(timestamp) = ? GROUP BY type", (today,))
    stats = dict(c.fetchall())
    
    conn.close()
    return stats

# Initialiser au démarrage
init_db()