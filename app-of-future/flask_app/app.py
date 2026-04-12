from flask import Flask, request, jsonify, render_template, Response
from flask_cors import CORS
import os
import json
import re
import sqlite3
from datetime import datetime
from pathlib import Path
import requests
from dotenv import load_dotenv
import logging

try:
    from twilio.rest import Client
    from twilio.twiml.messaging_response import MessagingResponse
    from twilio.twiml.voice_response import Gather, VoiceResponse

    TWILIO_AVAILABLE = True
except ImportError:
    TWILIO_AVAILABLE = False
    Client = None
    MessagingResponse = None
    Gather = None
    VoiceResponse = None

try:
    from custom_ai import get_ai_response

    CUSTOM_AI_AVAILABLE = True
except ImportError:
    CUSTOM_AI_AVAILABLE = False

load_dotenv()

app = Flask(__name__)
CORS(app)
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("aria")

APP_DIR = Path(__file__).resolve().parent
PROJECT_DIR = APP_DIR.parent
DATA_DIR = PROJECT_DIR / "data"
DB_PATH = DATA_DIR / "aria_main.db"

EMERGENCY_KEYWORDS = [
    "emergency",
    "urgent",
    "help",
    "accident",
    "hospital",
    "police",
    "fire",
    "danger",
    "911",
]
SPAM_KEYWORDS = [
    "irs",
    "warrant",
    "lottery",
    "winner",
    "click here",
    "free money",
    "discount",
]

DEFAULT_SETTINGS = {
    "agent_enabled": False,
    "agent_name": "ARIA",
    "user_name": "Mohammed",
    "owner_phone": os.getenv("OWNER_PHONE", ""),
    "public_base_url": os.getenv("PUBLIC_BASE_URL", ""),
    "lm_studio_url": os.getenv(
        "LM_STUDIO_URL", "http://127.0.0.1:1234/v1/chat/completions"
    ),
    "lm_studio_model": os.getenv("LM_STUDIO_MODEL", "qwen2.5"),
    "ollama_url": os.getenv("OLLAMA_URL", "http://127.0.0.1:11434"),
    "ollama_model": os.getenv("OLLAMA_MODEL", "llama3"),
    "twilio_voice": os.getenv("TWILIO_VOICE", "alice"),
    "language": "en-US",
    "mode": "PHONE_MODE",
    "block_unknown_callers": True,
    "block_unknown_sms": True,
    "auto_reply_sms": True,
    "save_recordings": True,
    "screen_calls": True,
    "notify_on_emergency": True,
}


def utc_now():
    return datetime.utcnow().replace(microsecond=0).isoformat() + "Z"


def normalize_phone(phone):
    if not phone:
        return ""
    phone = re.sub(r"[^\d+]", "", phone.strip())
    if phone.startswith("00"):
        phone = "+" + phone[2:]
    return phone


def json_dumps(value):
    return json.dumps(value, ensure_ascii=True)


def connect_db():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def execute(query, params=(), fetchone=False, fetchall=False, commit=False):
    connection = connect_db()
    try:
        cursor = connection.execute(query, params)
        if commit:
            connection.commit()
        if fetchone:
            return cursor.fetchone()
        if fetchall:
            return cursor.fetchall()
        return None
    finally:
        connection.close()


def recursive_merge(base, updates):
    result = dict(base)
    for key, value in updates.items():
        if isinstance(value, dict) and isinstance(result.get(key), dict):
            result[key] = recursive_merge(result[key], value)
        else:
            result[key] = value
    return result


def load_settings():
    row = execute(
        "SELECT value FROM settings WHERE key = ?", ("app_settings",), fetchone=True
    )
    if not row:
        return dict(DEFAULT_SETTINGS)
    try:
        saved = json.loads(row["value"])
    except json.JSONDecodeError:
        saved = {}
    return recursive_merge(DEFAULT_SETTINGS, saved)


def save_settings(updates):
    merged = recursive_merge(load_settings(), updates)
    execute(
        "INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)",
        ("app_settings", json_dumps(merged)),
        commit=True,
    )
    return merged


def init_db():
    connection = connect_db()
    try:
        connection.executescript("""
            CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS contacts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                phone TEXT NOT NULL,
                normalized_phone TEXT NOT NULL UNIQUE,
                category TEXT NOT NULL DEFAULT 'known',
                notes TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS calls (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                call_sid TEXT UNIQUE,
                caller_number TEXT NOT NULL,
                caller_name TEXT NOT NULL DEFAULT '',
                known_contact INTEGER NOT NULL DEFAULT 0,
                blocked INTEGER NOT NULL DEFAULT 0,
                emergency INTEGER NOT NULL DEFAULT 0,
                spam INTEGER NOT NULL DEFAULT 0,
                status TEXT NOT NULL DEFAULT 'received',
                started_at TEXT NOT NULL,
                ended_at TEXT,
                transcript TEXT NOT NULL DEFAULT '',
                ai_summary TEXT NOT NULL DEFAULT '',
                ai_last_reply TEXT NOT NULL DEFAULT '',
                recording_url TEXT NOT NULL DEFAULT '',
                turns_json TEXT NOT NULL DEFAULT '[]'
            );
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                message_sid TEXT UNIQUE,
                sender_number TEXT NOT NULL,
                sender_name TEXT NOT NULL DEFAULT '',
                direction TEXT NOT NULL DEFAULT 'incoming',
                body TEXT NOT NULL,
                ai_reply TEXT NOT NULL DEFAULT '',
                classification TEXT NOT NULL DEFAULT 'unknown',
                blocked INTEGER NOT NULL DEFAULT 0,
                emergency INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                level TEXT NOT NULL,
                event_type TEXT NOT NULL,
                message TEXT NOT NULL,
                details TEXT NOT NULL DEFAULT '{}',
                created_at TEXT NOT NULL
            );
        """)
        connection.commit()
    finally:
        connection.close()
    save_settings({})


def log_event(level, event_type, message, details=None):
    execute(
        "INSERT INTO events (level, event_type, message, details, created_at) VALUES (?, ?, ?, ?, ?)",
        (level, event_type, message, json_dumps(details or {}), utc_now()),
        commit=True,
    )
    logger.info("%s: %s", event_type, message)


def list_contacts():
    rows = execute(
        "SELECT id, name, phone, category, notes, created_at FROM contacts ORDER BY name COLLATE NOCASE",
        fetchall=True,
    )
    return [dict(row) for row in rows]


def find_contact(phone):
    normalized = normalize_phone(phone)
    if not normalized:
        return None
    row = execute(
        "SELECT id, name, phone, category, notes, created_at FROM contacts WHERE normalized_phone = ?",
        (normalized,),
        fetchone=True,
    )
    return dict(row) if row else None


def add_contact(name, phone, category="known", notes=""):
    normalized = normalize_phone(phone)
    now = utc_now()
    execute(
        """
        INSERT OR REPLACE INTO contacts (id, name, phone, normalized_phone, category, notes, created_at)
        VALUES (COALESCE((SELECT id FROM contacts WHERE normalized_phone = ?), NULL), ?, ?, ?, ?, ?, COALESCE((SELECT created_at FROM contacts WHERE normalized_phone = ?), ?))
    """,
        (
            normalized,
            name.strip(),
            phone.strip(),
            normalized,
            category,
            notes.strip(),
            normalized,
            now,
        ),
        commit=True,
    )
    log_event("info", "contact_saved", f"Saved contact {name}", {"phone": phone})


def delete_contact(contact_id):
    execute("DELETE FROM contacts WHERE id = ?", (contact_id,), commit=True)
    log_event("info", "contact_deleted", f"Deleted contact #{contact_id}")


def list_calls(limit=9999):
    rows = execute(
        "SELECT * FROM calls ORDER BY started_at DESC LIMIT ?", (limit,), fetchall=True
    )
    calls = []
    for row in rows:
        item = dict(row)
        item["turns"] = json.loads(item.get("turns_json") or "[]")
        calls.append(item)
    return calls


def list_messages(limit=9999):
    rows = execute(
        "SELECT * FROM messages ORDER BY created_at DESC LIMIT ?",
        (limit,),
        fetchall=True,
    )
    return [dict(row) for row in rows]


def list_events(limit=9999):
    rows = execute(
        "SELECT * FROM events ORDER BY created_at DESC LIMIT ?", (limit,), fetchall=True
    )
    events = []
    for row in rows:
        item = dict(row)
        try:
            item["details"] = json.loads(item["details"])
        except json.JSONDecodeError:
            item["details"] = {}
        events.append(item)
    return events


def detect_emergency(text):
    return any(kw in (text or "").lower() for kw in EMERGENCY_KEYWORDS)


def detect_spam(text):
    return any(kw in (text or "").lower() for kw in SPAM_KEYWORDS)


def parse_json_response(content):
    if not content:
        return None
    text = content.strip()
    code_blocks = re.findall(r"```(?:json)?\s*(.*?)```", text, re.DOTALL)
    if code_blocks:
        text = code_blocks[0].strip()
    if not text.startswith("{"):
        start = text.find("{")
        end = text.rfind("}")
        if start != -1 and end != -1 and end > start:
            text = text[start : end + 1]
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return None


def ask_agent(user_text, interaction_type="command", contact=None, transcript=""):
    settings = load_settings()
    if CUSTOM_AI_AVAILABLE:
        try:
            return get_ai_response(
                message=user_text,
                interaction_type=interaction_type,
                known_contact=bool(contact),
                contact_name=contact.get("name") if contact else "",
                user_name=settings.get("user_name", "Mohammed"),
                agent_name=settings.get("agent_name", "ARIA"),
            )
        except Exception as e:
            logger.warning(f"Custom AI error: {e}")

    # Fallback logic (from main.py)
    emergency = detect_emergency(user_text)
    spam = detect_spam(user_text)
    return {
        "reply": "Message received and saved.",
        "action": "end" if interaction_type == "sms" else "take_message",
        "summary": user_text[:100],
        "classification": "urgent" if emergency else "normal",
        "is_emergency": emergency,
        "is_spam": spam,
        "caller_intent": "general",
        "should_block": spam,
        "provider": "fallback",
    }


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/static/<path:path>")
def send_static(path):
    return app.send_static_file(path)


@app.route("/iphone")
def iphone():
    return render_template("iphone.html")


@app.route("/health")
def health():
    return jsonify({"status": "ok", "time": utc_now()})


@app.route("/api/data")
@app.route("/api/status")
def api_status():
    settings = load_settings()
    return jsonify(
        {
            "message": "ARIA Flask backend is ready",
            "status": "running",
            "mode": settings.get("mode", "PHONE_MODE"),
            "agent_enabled": settings.get("agent_enabled", False),
        }
    )


@app.route("/api/dashboard")
def api_dashboard():
    settings = load_settings()
    return jsonify(
        {
            "status": "running",
            "settings": settings,
            "stats": {
                "calls_total": len(list_calls(1)),
                "messages_total": len(list_messages(1)),
            },
            "calls": list_calls(5),
            "messages": list_messages(5),
            "contacts": list_contacts(),
        }
    )


@app.route("/api/contacts", methods=["GET", "POST"])
def api_contacts():
    if request.method == "GET":
        return jsonify(list_contacts())
    data = request.get_json() or {}
    add_contact(data.get("name", ""), data.get("phone", ""))
    return jsonify(list_contacts())


@app.route("/api/contacts/<int:contact_id>", methods=["DELETE"])
def api_delete_contact(contact_id):
    delete_contact(contact_id)
    return jsonify(list_contacts())


@app.route("/api/calls")
def api_calls():
    return jsonify(list_calls())


@app.route("/api/messages")
def api_messages():
    return jsonify(list_messages())


@app.route("/api/events")
def api_events():
    return jsonify(list_events())


@app.route("/ask", methods=["POST"])
@app.route("/api/chat", methods=["POST"])
def api_chat():
    data = request.get_json() or {}
    message = data.get("message", "")
    if not message:
        return jsonify({"success": False, "error": "Message required"}), 400
    result = ask_agent(message, "command")
    return jsonify({"success": True, "response": result})


@app.route("/api/test-ai", methods=["POST"])
def api_test_ai():
    data = request.get_json() or {}
    result = ask_agent(data.get("message", ""), data.get("type", "command"))
    return jsonify({"success": True, "result": result})


# Twilio webhook stubs (for future)
@app.route("/incoming-call", methods=["POST"])
def incoming_call():
    return Response(
        "<?xml version='1.0'?><Response><Say>Hello from ARIA</Say></Response>",
        mimetype="text/xml",
    )


@app.route("/incoming-sms", methods=["POST"])
def incoming_sms():
    return Response(
        MessagingResponse() if TWILIO_AVAILABLE else MessagingResponse(),
        mimetype="text/xml",
    )


if __name__ == "__main__":
    init_db()
    print("=== ARIA Phone Agent ===")
    print("Dashboard: http://localhost:5000")
    print("Run: cd app-of-future/flask_app && flask run")
    app.run(debug=True, host="0.0.0.0", port=5000)
