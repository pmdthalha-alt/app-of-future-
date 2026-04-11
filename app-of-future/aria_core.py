import os
import json
import sqlite3
import logging
from datetime import datetime
from pathlib import Path
from flask import Flask, request, jsonify
from flask_cors import CORS
import requests
from dotenv import load_dotenv

# Configuration
load_dotenv()
BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(exist_ok=True)
DB_PATH = DATA_DIR / "aria_unified.db"

app = Flask(__name__)
CORS(app)
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("ARIA_CORE")

# --- Database Setup ---
def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with get_db() as conn:
        conn.execute('''CREATE TABLE IF NOT EXISTS interactions 
            (id INTEGER PRIMARY KEY AUTOINCREMENT, type TEXT, sender TEXT, content TEXT, 
             response TEXT, timestamp DATETIME DEFAULT CURRENT_TIMESTAMP)''')
        conn.execute('''CREATE TABLE IF NOT EXISTS settings 
            (key TEXT PRIMARY KEY, value TEXT)''')
        conn.commit()

# --- AI Logic (Unified Fallback) ---
def get_ai_response(text):
    # 1. Try Local AI (LM Studio/Ollama)
    try:
        res = requests.post("http://localhost:1234/v1/chat/completions", 
            json={"messages": [{"role": "user", "content": text}]}, timeout=2)
        if res.status_code == 200:
            return res.json()['choices'][0]['message']['content']
    except:
        pass

    # 2. Try Hugging Face (Free Cloud)
    try:
        api_url = "https://api-inference.huggingface.co/models/microsoft/DialoGPT-medium"
        res = requests.post(api_url, json={"inputs": text}, timeout=5)
        if res.status_code == 200:
            return res.json()[0]['generated_text']
    except:
        pass

    # 3. Rule-based Fallback
    return "I've received your message and notified Mohammed. I'll get back to you shortly."

# --- API Endpoints ---

@app.route('/api/status', methods=['GET'])
def status():
    return jsonify({
        "status": "online",
        "database": str(DB_PATH),
        "agent_name": "ARIA",
        "enabled": True,
        "stats": {"calls_handled": 0, "messages_handled": 0}
    })

@app.route('/incoming-call', methods=['POST'])
@app.route('/api/call', methods=['POST'])
def handle_call():
    data = request.json or request.form.to_dict()
    caller = data.get('from') or data.get('From', 'Unknown')
    
    reply = "Hello, this is ARIA, Mohammed's assistant. How can I help?"
    
    with get_db() as conn:
        conn.execute("INSERT INTO interactions (type, sender, content, response) VALUES (?, ?, ?, ?)",
                    ('call', caller, 'Incoming Call', reply))
        conn.commit()
        
    return jsonify({"action": "speak", "text": reply})

@app.route('/incoming-sms', methods=['POST'])
@app.route('/api/message', methods=['POST'])
def handle_sms():
    data = request.json or request.form.to_dict()
    sender = data.get('from') or data.get('From', 'Unknown')
    content = data.get('message') or data.get('Body', '')
    
    response_text = get_ai_response(content)
    
    with get_db() as conn:
        conn.execute("INSERT INTO interactions (type, sender, content, response) VALUES (?, ?, ?, ?)",
                    ('sms', sender, content, response_text))
        conn.commit()
        
    return jsonify({"reply": response_text})

@app.route('/api/ask', methods=['POST'])
def ask_ai():
    data = request.get_json()
    user_input = data.get('message', '')
    return jsonify({"response": get_ai_response(user_input)})

@app.route('/api/history', methods=['GET'])
def get_history():
    with get_db() as conn:
        rows = conn.execute("SELECT * FROM interactions ORDER BY timestamp DESC LIMIT 50").fetchall()
        return jsonify([dict(row) for row in rows])

if __name__ == '__main__':
    init_db()
    app.run(host='0.0.0.0', port=5000)