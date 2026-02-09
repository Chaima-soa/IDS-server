#!/usr/bin/env python3
# Dashboard NIDS - Dynamique et Créatif
from flask import Flask, render_template_string, jsonify
from collector import clients_data
from database import get_recent_alerts, get_stats_today
import traceback

app = Flask(__name__)

HTML = """
<!DOCTYPE html>
<html lang="fr">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>🛡️ NIDS Dashboard - Surveillance Réseau</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        
        body {
            font-family: 'Inter', 'Segoe UI', sans-serif;
            background: linear-gradient(135deg, #0f0c29, #302b63, #24243e);
            color: #fff;
            padding: 20px;
            min-height: 100vh;
        }
        
        .header {
            text-align: center;
            margin-bottom: 30px;
            animation: fadeInDown 0.8s ease;
        }
        
        .header h1 {
            font-size: 3em;
            background: linear-gradient(90deg, #00f260, #0575e6);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            margin-bottom: 10px;
        }
        
        .live-badge {
            display: inline-flex;
            align-items: center;
            gap: 8px;
            background: rgba(0, 255, 0, 0.1);
            padding: 8px 16px;
            border-radius: 20px;
            border: 1px solid #00ff00;
        }
        
        .pulse {
            width: 12px;
            height: 12px;
            background: #00ff00;
            border-radius: 50%;
            animation: pulse 2s infinite;
        }
        
        @keyframes pulse {
            0%, 100% { opacity: 1; transform: scale(1); }
            50% { opacity: 0.5; transform: scale(1.2); }
        }
        
        .stats-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
            gap: 20px;
            margin-bottom: 30px;
            animation: fadeInUp 0.8s ease;
        }
        
        .stat-card {
            background: rgba(255, 255, 255, 0.05);
            backdrop-filter: blur(10px);
            border-radius: 15px;
            padding: 25px;
            border: 1px solid rgba(255, 255, 255, 0.1);
            transition: all 0.3s ease;
            position: relative;
            overflow: hidden;
        }
        
        .stat-card::before {
            content: '';
            position: absolute;
            top: -50%;
            left: -50%;
            width: 200%;
            height: 200%;
            background: linear-gradient(45deg, transparent, rgba(255,255,255,0.1), transparent);
            transform: rotate(45deg);
            transition: 0.5s;
        }
        
        .stat-card:hover::before {
            left: 100%;
        }
        
        .stat-card:hover {
            transform: translateY(-5px);
            border-color: rgba(255, 255, 255, 0.3);
            box-shadow: 0 10px 30px rgba(0, 0, 0, 0.3);
        }
        
        .stat-icon {
            font-size: 2.5em;
            margin-bottom: 10px;
        }
        
        .stat-label {
            font-size: 0.9em;
            opacity: 0.7;
            text-transform: uppercase;
            letter-spacing: 1px;
        }
        
        .stat-value {
            font-size: 2.5em;
            font-weight: bold;
            margin: 10px 0;
            background: linear-gradient(90deg, #00f260, #0575e6);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
        }
        
        .stat-value.danger {
            background: linear-gradient(90deg, #ff416c, #ff4b2b);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
        }
        
        .section {
            background: rgba(255, 255, 255, 0.05);
            backdrop-filter: blur(10px);
            border-radius: 15px;
            padding: 25px;
            margin-bottom: 25px;
            border: 1px solid rgba(255, 255, 255, 0.1);
            animation: fadeIn 1s ease;
        }
        
        .section-title {
            font-size: 1.5em;
            margin-bottom: 20px;
            display: flex;
            align-items: center;
            gap: 10px;
        }
        
        .agent-card {
            background: rgba(255, 255, 255, 0.08);
            border-radius: 12px;
            padding: 20px;
            margin-bottom: 15px;
            border-left: 4px solid #00ff00;
            transition: all 0.3s ease;
        }
        
        .agent-card.warning {
            border-left-color: #ffa500;
            background: rgba(255, 165, 0, 0.1);
        }
        
        .agent-card.danger {
            border-left-color: #ff4b4b;
            background: rgba(255, 75, 75, 0.1);
            animation: shake 0.5s ease;
        }
        
        @keyframes shake {
            0%, 100% { transform: translateX(0); }
            25% { transform: translateX(-10px); }
            75% { transform: translateX(10px); }
        }
        
        .agent-header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 15px;
        }
        
        .agent-name {
            font-size: 1.2em;
            font-weight: bold;
        }
        
        .badge {
            display: inline-block;
            padding: 5px 12px;
            border-radius: 20px;
            font-size: 0.75em;
            font-weight: bold;
            text-transform: uppercase;
            letter-spacing: 0.5px;
            margin-left: 10px;
        }
        
        .badge-success { background: #00ff00; color: #000; }
        .badge-warning { background: #ffa500; color: #000; }
        .badge-danger { background: #ff4b4b; color: #fff; animation: blink 1s infinite; }
        
        @keyframes blink {
            0%, 100% { opacity: 1; }
            50% { opacity: 0.5; }
        }
        
        .metrics {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
            gap: 15px;
            margin-top: 15px;
        }
        
        .metric {
            background: rgba(0, 0, 0, 0.3);
            padding: 12px;
            border-radius: 8px;
        }
        
        .metric-label {
            font-size: 0.85em;
            opacity: 0.7;
            margin-bottom: 5px;
        }
        
        .metric-value {
            font-size: 1.3em;
            font-weight: bold;
        }
        
        .progress-bar {
            width: 100%;
            height: 8px;
            background: rgba(255, 255, 255, 0.1);
            border-radius: 10px;
            overflow: hidden;
            margin-top: 8px;
        }
        
        .progress-fill {
            height: 100%;
            background: linear-gradient(90deg, #00ff00, #00cc00);
            border-radius: 10px;
            transition: width 0.5s ease, background 0.3s ease;
        }
        
        .progress-fill.warning {
            background: linear-gradient(90deg, #ffa500, #ff8c00);
        }
        
        .progress-fill.danger {
            background: linear-gradient(90deg, #ff4b4b, #cc0000);
        }
        
        .attack-item {
            background: rgba(255, 75, 75, 0.15);
            border: 1px solid #ff4b4b;
            border-radius: 10px;
            padding: 15px;
            margin: 10px 0;
            animation: slideInLeft 0.5s ease;
        }
        
        .attack-header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 10px;
        }
        
        .attack-type {
            font-size: 1.1em;
            font-weight: bold;
            color: #ff4b4b;
        }
        
        .attack-source {
            font-family: 'Courier New', monospace;
            background: rgba(0, 0, 0, 0.3);
            padding: 5px 10px;
            border-radius: 5px;
            font-size: 0.9em;
        }
        
        .alert-item {
            background: rgba(255, 255, 255, 0.05);
            border-left: 3px solid #ff4b4b;
            border-radius: 8px;
            padding: 15px;
            margin: 10px 0;
            transition: all 0.3s ease;
        }
        
        .alert-item:hover {
            background: rgba(255, 255, 255, 0.1);
            transform: translateX(5px);
        }
        
        .alert-meta {
            display: flex;
            justify-content: space-between;
            font-size: 0.85em;
            opacity: 0.7;
            margin-top: 8px;
        }
        
        .empty-state {
            text-align: center;
            padding: 50px;
            opacity: 0.5;
        }
        
        .empty-state-icon {
            font-size: 4em;
            margin-bottom: 20px;
        }
        
        .refresh-info {
            text-align: center;
            margin-top: 30px;
            opacity: 0.6;
            font-size: 0.9em;
        }
        
        @keyframes fadeIn {
            from { opacity: 0; }
            to { opacity: 1; }
        }
        
        @keyframes fadeInUp {
            from { opacity: 0; transform: translateY(20px); }
            to { opacity: 1; transform: translateY(0); }
        }
        
        @keyframes fadeInDown {
            from { opacity: 0; transform: translateY(-20px); }
            to { opacity: 1; transform: translateY(0); }
        }
        
        @keyframes slideInLeft {
            from { opacity: 0; transform: translateX(-20px); }
            to { opacity: 1; transform: translateX(0); }
        }
        
        .severity-CRITICAL { color: #ff0000; font-weight: bold; }
        .severity-HIGH { color: #ff6b6b; }
        .severity-MEDIUM { color: #ffa500; }
        .severity-LOW { color: #ffff00; }
    </style>
</head>
<body>
    <div class="header">
        <h1>🛡️ NIDS Dashboard</h1>
        <div class="live-badge">
            <div class="pulse"></div>
            <span>Surveillance en Temps Réel</span>
        </div>
    </div>
    
    <div class="stats-grid">
        <div class="stat-card">
            <div class="stat-icon">📊</div>
            <div class="stat-label">Alertes Aujourd'hui</div>
            <div class="stat-value {% if stats.total > 0 %}danger{% endif %}">{{ stats.total }}</div>
        </div>
        
        <div class="stat-card">
            <div class="stat-icon">💻</div>
            <div class="stat-label">Agents Actifs</div>
            <div class="stat-value">{{ clients|length }}</div>
        </div>
        
        <div class="stat-card">
            <div class="stat-icon">🚨</div>
            <div class="stat-label">Alertes Récentes</div>
            <div class="stat-value {% if alerts|length > 10 %}danger{% endif %}">{{ alerts|length }}</div>
        </div>
        
        <div class="stat-card">
            <div class="stat-icon">⚡</div>
            <div class="stat-label">Statut Système</div>
            <div class="stat-value" style="font-size: 1.5em;">
                {% if clients|length > 0 %}
                    <span style="color: #00ff00;">● ACTIF</span>
                {% else %}
                    <span style="color: #ff4b4b;">● INACTIF</span>
                {% endif %}
            </div>
        </div>
    </div>
    
    <div class="section">
        <h2 class="section-title">🖥️ Agents Surveillés</h2>
        {% if clients %}
            {% for ip, data in clients.items() %}
            <div class="agent-card {% if data.attack_count > 0 %}danger{% elif data.is_anomaly %}warning{% endif %}">
                <div class="agent-header">
                    <div>
                        <span class="agent-name">{{ data.agent_name }}</span>
                        <span style="opacity: 0.7; font-family: 'Courier New';">({{ ip }})</span>
                        
                        {% if data.attack_count > 0 %}
                        <span class="badge badge-danger">🚨 {{ data.attack_count }} ATTAQUE(S)</span>
                        {% elif data.is_anomaly %}
                        <span class="badge badge-warning">⚠️ ANOMALIE</span>
                        {% else %}
                        <span class="badge badge-success">✓ NORMAL</span>
                        {% endif %}
                    </div>
                    <div style="opacity: 0.6; font-size: 0.9em;">{{ data.timestamp[11:19] }}</div>
                </div>
                
                <div class="metrics">
                    <div class="metric">
                        <div class="metric-label">CPU</div>
                        <div class="metric-value">{{ "%.1f"|format(data.cpu_percent) }}%</div>
                        <div class="progress-bar">
                            <div class="progress-fill {% if data.cpu_percent > 80 %}danger{% elif data.cpu_percent > 50 %}warning{% endif %}" 
                                 style="width: {{ data.cpu_percent }}%"></div>
                        </div>
                    </div>
                    
                    <div class="metric">
                        <div class="metric-label">RAM</div>
                        <div class="metric-value">{{ "%.1f"|format(data.memory_percent) }}%</div>
                        <div class="progress-bar">
                            <div class="progress-fill {% if data.memory_percent > 80 %}danger{% elif data.memory_percent > 50 %}warning{% endif %}" 
                                 style="width: {{ data.memory_percent }}%"></div>
                        </div>
                    </div>
                    
                    <div class="metric">
                        <div class="metric-label">Anomalie IA</div>
                        <div class="metric-value">{{ "%.1f"|format(data.anomaly_score) }}</div>
                        <div class="progress-bar">
                            {% set anomaly_width = data.anomaly_score if data.anomaly_score < 100 else 100 %}
                            <div class="progress-fill {% if data.anomaly_score > 50 %}danger{% elif data.anomaly_score > 30 %}warning{% endif %}" 
                                 style="width: {{ anomaly_width }}%"></div>
                        </div>
                    </div>
                    
                    <div class="metric">
                        <div class="metric-label">Processus</div>
                        <div class="metric-value">{{ data.process_count }}</div>
                    </div>
                </div>
                
                {% if data.detected_attacks %}
                <div style="margin-top: 20px;">
                    <strong style="color: #ff4b4b; font-size: 1.1em;">🚨 Attaques Détectées:</strong>
                    {% for attack in data.detected_attacks %}
                    <div class="attack-item">
                        <div class="attack-header">
                            <div>
                                <span class="attack-type">{{ attack.type }}</span>
                                <span class="badge badge-danger severity-{{ attack.severity }}">{{ attack.severity }}</span>
                            </div>
                            <div class="attack-source">
                                {{ attack.source }}
                                {% if attack.port and attack.port != 'ICMP' %}
                                :{{ attack.port }}
                                {% endif %}
                            </div>
                        </div>
                        <div style="opacity: 0.9;">{{ attack.details }}</div>
                    </div>
                    {% endfor %}
                </div>
                {% endif %}
            </div>
            {% endfor %}
        {% else %}
            <div class="empty-state">
                <div class="empty-state-icon">🔍</div>
                <div>Aucun agent connecté</div>
            </div>
        {% endif %}
    </div>
    
    <div class="section">
        <h2 class="section-title">📋 Historique des Alertes (20 dernières)</h2>
        {% if alerts %}
            {% for alert in alerts %}
            <div class="alert-item">
                <div style="display: flex; justify-content: space-between; align-items: start;">
                    <div>
                        <strong style="color: #ff6b6b; font-size: 1.1em;">{{ alert[2] }}</strong>
                        <div style="margin-top: 5px;">Source: <span style="font-family: 'Courier New';">{{ alert[3] }}</span></div>
                        {% if alert[4] %}
                        <div style="margin-top: 5px; opacity: 0.8;">{{ alert[4] }}</div>
                        {% endif %}
                    </div>
                </div>
                <div class="alert-meta">
                    <span>{{ alert[1][:19] }}</span>
                    <span>ID: #{{ alert[0] }}</span>
                </div>
            </div>
            {% endfor %}
        {% else %}
            <div class="empty-state">
                <div class="empty-state-icon">✅</div>
                <div>Aucune alerte enregistrée</div>
            </div>
        {% endif %}
    </div>
    
    <div class="refresh-info">
        🔄 Actualisation automatique toutes les 5 secondes
    </div>
    
    <script>
        setTimeout(() => location.reload(), 5000);
    </script>
</body>
</html>
"""

@app.route("/")
def index():
    try:
        stats_data = get_stats_today()
        stats_data['total'] = sum(stats_data.values())
        alerts = get_recent_alerts(20)
        
        return render_template_string(HTML, clients=clients_data, stats=stats_data, alerts=alerts)
    except Exception as e:
        error_trace = traceback.format_exc()
        return f"""
        <html>
        <body style="background: #1a1a2e; color: #ff6b6b; padding: 20px; font-family: monospace;">
            <h1>❌ ERREUR</h1>
            <h3>{str(e)}</h3>
            <pre style="background: #000; padding: 20px; border-radius: 10px;">{error_trace}</pre>
        </body>
        </html>
        """

@app.route("/api/agents")
def api_agents():
    return jsonify(clients_data)

@app.route("/api/alerts")
def api_alerts():
    alerts = get_recent_alerts(50)
    return jsonify([{
        "id": a[0],
        "timestamp": a[1],
        "type": a[2],
        "source_ip": a[3],
        "details": a[4]
    } for a in alerts])

def start_dashboard_server(host="0.0.0.0", port=8080):
    print(f"📊 Dashboard démarré sur http://{host}:{port}")
    app.run(host=host, port=port, threaded=True, debug=False, use_reloader=False)