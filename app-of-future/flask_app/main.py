import json
import logging
import os
import re
import sqlite3
import time
from datetime import datetime
from pathlib import Path
from functools import wraps
from typing import Any, Optional

import requests
from dotenv import load_dotenv
from flask import Flask, Response, jsonify, render_template, request
from flask_cors import CORS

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


APP_DIR = Path(__file__).resolve().parent
PROJECT_DIR = APP_DIR.parent
DATA_DIR = PROJECT_DIR / "data"
DB_PATH = DATA_DIR / "aria_main.db"

env_path = PROJECT_DIR / ".env"
if env_path.exists():
    load_dotenv(env_path)
else:
    load_dotenv()

if os.getenv("VERCEL") == "1":
    DB_PATH = ":memory:"

app = Flask(__name__)
CORS(app)

logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger("aria-main")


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
    connection = sqlite3.connect(DB_PATH, timeout=10)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA journal_mode=WAL")
    return connection


def execute(query, params=(), fetchone=False, fetchall=False, commit=False):
    connection = None
    try:
        connection = connect_db()
        cursor = connection.execute(query, params)
        if commit:
            connection.commit()
        if fetchone:
            return cursor.fetchone()
        if fetchall:
            return cursor.fetchall()
        return None
    except sqlite3.Error as e:
        logger.error(f"Database error: {e}")
        if connection and commit:
            connection.rollback()
        raise
    finally:
        if connection:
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
        "SELECT value FROM settings WHERE key = ?",
        ("app_settings",),
        fetchone=True,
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
        connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );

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
            """
        )
        connection.commit()
    finally:
        connection.close()

    save_settings({})


def log_event(level, event_type, message, details=None):
    execute(
        """
        INSERT INTO events (level, event_type, message, details, created_at)
        VALUES (?, ?, ?, ?, ?)
        """,
        (level, event_type, message, json_dumps(details or {}), utc_now()),
        commit=True,
    )
    logger.info("%s: %s", event_type, message)


def list_contacts():
    rows = execute(
        """
        SELECT id, name, phone, category, notes, created_at
        FROM contacts
        ORDER BY name COLLATE NOCASE
        """,
        fetchall=True,
    )
    return [dict(row) for row in rows]


def find_contact(phone):
    normalized = normalize_phone(phone)
    if not normalized:
        return None
    row = execute(
        """
        SELECT id, name, phone, category, notes, created_at
        FROM contacts
        WHERE normalized_phone = ?
        """,
        (normalized,),
        fetchone=True,
    )
    return dict(row) if row else None


def add_contact(name, phone, category="known", notes=""):
    normalized = normalize_phone(phone)
    now = utc_now()
    execute(
        """
        INSERT OR REPLACE INTO contacts (
            id, name, phone, normalized_phone, category, notes, created_at
        )
        VALUES (
            COALESCE((SELECT id FROM contacts WHERE normalized_phone = ?), NULL),
            ?, ?, ?, ?, ?, COALESCE((SELECT created_at FROM contacts WHERE normalized_phone = ?), ?)
        )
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


def create_call_session(call_sid, caller_number, caller_name="", known_contact=False):
    execute(
        """
        INSERT OR IGNORE INTO calls (
            call_sid, caller_number, caller_name, known_contact, started_at
        ) VALUES (?, ?, ?, ?, ?)
        """,
        (
            call_sid,
            caller_number,
            caller_name,
            1 if known_contact else 0,
            utc_now(),
        ),
        commit=True,
    )


def get_call_by_sid(call_sid):
    row = execute("SELECT * FROM calls WHERE call_sid = ?", (call_sid,), fetchone=True)
    return dict(row) if row else None


def update_call(call_sid, **fields):
    if not fields:
        return
    assignments = ", ".join(f"{key} = ?" for key in fields.keys())
    values = list(fields.values())
    values.append(call_sid)
    execute(
        f"UPDATE calls SET {assignments} WHERE call_sid = ?",
        tuple(values),
        commit=True,
    )


def append_call_turn(call_sid, speaker, text):
    call = get_call_by_sid(call_sid)
    if not call:
        return
    turns = json.loads(call.get("turns_json") or "[]")
    turns.append({"speaker": speaker, "text": text, "at": utc_now()})
    transcript = call.get("transcript") or ""
    transcript += f"{speaker.title()}: {text}\n"
    update_call(call_sid, turns_json=json_dumps(turns), transcript=transcript)


def list_calls(limit=9999):
    rows = execute(
        "SELECT * FROM calls ORDER BY started_at DESC LIMIT ?",
        (limit,),
        fetchall=True,
    )
    calls = []
    for row in rows:
        item = dict(row)
        item["turns"] = json.loads(item.get("turns_json") or "[]")
        calls.append(item)
    return calls


def save_message(
    message_sid,
    sender_number,
    body,
    direction="incoming",
    sender_name="",
    ai_reply="",
    classification="unknown",
    blocked=False,
    emergency=False,
):
    execute(
        """
        INSERT OR REPLACE INTO messages (
            id, message_sid, sender_number, sender_name, direction, body,
            ai_reply, classification, blocked, emergency, created_at
        )
        VALUES (
            COALESCE((SELECT id FROM messages WHERE message_sid = ?), NULL),
            ?, ?, ?, ?, ?, ?, ?, ?, ?, COALESCE((SELECT created_at FROM messages WHERE message_sid = ?), ?)
        )
        """,
        (
            message_sid,
            message_sid,
            sender_number,
            sender_name,
            direction,
            body,
            ai_reply,
            classification,
            1 if blocked else 0,
            1 if emergency else 0,
            message_sid,
            utc_now(),
        ),
        commit=True,
    )


def list_messages(limit=9999):
    rows = execute(
        """
        SELECT *
        FROM messages
        ORDER BY created_at DESC
        LIMIT ?
        """,
        (limit,),
        fetchall=True,
    )
    return [dict(row) for row in rows]


def list_events(limit=9999):
    rows = execute(
        """
        SELECT *
        FROM events
        ORDER BY created_at DESC
        LIMIT ?
        """,
        (limit,),
        fetchall=True,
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
    lowered = (text or "").lower()
    return any(keyword in lowered for keyword in EMERGENCY_KEYWORDS)


def detect_spam(text):
    lowered = (text or "").lower()
    return any(keyword in lowered for keyword in SPAM_KEYWORDS)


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


def build_system_prompt(settings, interaction_type, contact, transcript):
    contact_line = "unknown contact"
    if contact:
        contact_line = f"{contact['name']} ({contact['category']})"

    return f"""
You are {settings["agent_name"]}, the personal AI phone agent for {settings["user_name"]}.

Your job:
- answer or screen calls and texts when the agent is enabled
- speak briefly and clearly
- classify urgency, spam, and caller intent
- never reveal private information
- block or ignore unknown people if the rules require it

Current interaction type: {interaction_type}
Current mode: {settings["mode"]}
Known contact: {contact_line}
Block unknown callers: {settings["block_unknown_callers"]}
Block unknown sms: {settings["block_unknown_sms"]}
Transcript so far:
{transcript or "No previous transcript"}

Return only JSON with exactly these keys:
{{
  "reply": "what ARIA should say or text back",
  "action": "continue|take_message|end|block|ignore",
  "summary": "short summary for the owner",
  "classification": "urgent|normal|spam|blocked|message_taken",
  "is_emergency": true,
  "is_spam": false,
  "caller_intent": "what the person wants",
  "should_block": false
}}
""".strip()


def request_lm_studio(settings, system_prompt, user_text):
    for attempt in range(3):
        try:
            response = requests.post(
                settings["lm_studio_url"],
                json={
                    "model": settings["lm_studio_model"],
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_text},
                    ],
                    "temperature": 0.3,
                    "max_tokens": 500,
                },
                timeout=45,
            )
            response.raise_for_status()
            return response.json()["choices"][0]["message"]["content"], "lmstudio"
        except requests.RequestException as e:
            logger.warning(f"LM Studio attempt {attempt + 1} failed: {e}")
            if attempt < 2:
                time.sleep(1)
    raise requests.RequestException("LM Studio failed after 3 attempts")


def request_ollama(settings, system_prompt, user_text):
    for attempt in range(3):
        try:
            response = requests.post(
                f"{settings['ollama_url'].rstrip('/')}/api/chat",
                json={
                    "model": settings["ollama_model"],
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_text},
                    ],
                    "stream": False,
                },
                timeout=45,
            )
            response.raise_for_status()
            return response.json()["message"]["content"], "ollama"
        except requests.RequestException as e:
            logger.warning(f"Ollama attempt {attempt + 1} failed: {e}")
            if attempt < 2:
                time.sleep(1)
    raise requests.RequestException("Ollama failed after 3 attempts")


def fallback_agent_result(user_text, interaction_type, settings, contact):
    emergency = detect_emergency(user_text)
    spam = detect_spam(user_text)
    is_unknown = contact is None

    if interaction_type == "call":
        if is_unknown and settings["block_unknown_callers"]:
            return {
                "reply": "This number is not approved for live calls. Goodbye.",
                "action": "block",
                "summary": "Unknown caller was blocked.",
                "classification": "blocked",
                "is_emergency": False,
                "is_spam": False,
                "caller_intent": "unknown",
                "should_block": True,
            }
        if emergency:
            return {
                "reply": "I am marking this as urgent and saving your message now.",
                "action": "take_message",
                "summary": "Possible emergency caller. Review immediately.",
                "classification": "urgent",
                "is_emergency": True,
                "is_spam": False,
                "caller_intent": "urgent help",
                "should_block": False,
            }
        return {
            "reply": "Please tell me briefly what you need and I will save it.",
            "action": "take_message",
            "summary": "Caller requested a callback.",
            "classification": "normal",
            "is_emergency": False,
            "is_spam": spam,
            "caller_intent": "general inquiry",
            "should_block": False,
        }

    if interaction_type == "sms":
        if is_unknown and settings["block_unknown_sms"]:
            return {
                "reply": "",
                "action": "ignore",
                "summary": "Unknown SMS was blocked.",
                "classification": "blocked",
                "is_emergency": False,
                "is_spam": False,
                "caller_intent": "unknown",
                "should_block": True,
            }
        if emergency:
            return {
                "reply": "Your message has been marked urgent and saved for immediate review.",
                "action": "end",
                "summary": "Urgent SMS received.",
                "classification": "urgent",
                "is_emergency": True,
                "is_spam": False,
                "caller_intent": "urgent help",
                "should_block": False,
            }
        return {
            "reply": "Message received. I have saved it for review.",
            "action": "end",
            "summary": "SMS saved.",
            "classification": "normal",
            "is_emergency": False,
            "is_spam": spam,
            "caller_intent": "general message",
            "should_block": False,
        }

    return {
        "reply": "I am ready. Ask me to test calls, texts, or settings.",
        "action": "end",
        "summary": "Dashboard command processed.",
        "classification": "normal",
        "is_emergency": False,
        "is_spam": False,
        "caller_intent": "dashboard command",
        "should_block": False,
    }


def normalize_agent_result(
    result, user_text, interaction_type, settings, contact, raw_text
):
    base = fallback_agent_result(user_text, interaction_type, settings, contact)
    if not result:
        if raw_text:
            base["reply"] = raw_text[:240]
        return base

    normalized = {
        "reply": str(result.get("reply") or base["reply"]),
        "action": str(result.get("action") or base["action"]).lower(),
        "summary": str(result.get("summary") or base["summary"]),
        "classification": str(result.get("classification") or base["classification"]),
        "is_emergency": bool(result.get("is_emergency", base["is_emergency"])),
        "is_spam": bool(result.get("is_spam", base["is_spam"])),
        "caller_intent": str(result.get("caller_intent") or base["caller_intent"]),
        "should_block": bool(result.get("should_block", base["should_block"])),
    }

    if normalized["action"] not in {
        "continue",
        "take_message",
        "end",
        "block",
        "ignore",
    }:
        normalized["action"] = base["action"]

    if (
        interaction_type == "call"
        and contact is None
        and settings["block_unknown_callers"]
    ):
        normalized["action"] = "block"
        normalized["should_block"] = True
        normalized["classification"] = "blocked"
        normalized["reply"] = "This number is not approved for live calls. Goodbye."

    if interaction_type == "sms" and contact is None and settings["block_unknown_sms"]:
        normalized["action"] = "ignore"
        normalized["should_block"] = True
        normalized["classification"] = "blocked"
        normalized["reply"] = ""

    return normalized


def ask_agent(user_text, interaction_type="command", contact=None, transcript=""):
    settings = load_settings()

    # Try custom_ai first (has LM Studio and Ollama support)
    try:
        from custom_ai import get_ai_response

        phone = contact.get("phone") if contact else ""

        return get_ai_response(
            message=user_text,
            interaction_type=interaction_type,
            known_contact=bool(contact),
            contact_name=contact.get("name") if contact else "",
            user_name=settings.get("user_name", "Mohammed"),
            agent_name=settings.get("agent_name", "ARIA"),
        )
    except ImportError:
        pass

    # Fallback to free_ai_api (rule-based)
    try:
        from free_ai_api import process_ai_request

        return process_ai_request(
            message=user_text,
            interaction_type=interaction_type,
            known_contact=bool(contact),
            contact_name=contact.get("name") if contact else "",
            user_name=settings.get("user_name", "Mohammed"),
            agent_name=settings.get("agent_name", "ARIA"),
        )
    except ImportError:
        pass

    # Final fallback: rule-based
    return {
        "reply": "Message saved.",
        "action": "end",
        "summary": user_text[:120],
        "classification": "normal",
        "is_emergency": False,
        "is_spam": False,
        "caller_intent": "general",
        "should_block": False,
        "provider": "fallback",
    }


def get_twilio_client():
    account_sid = os.getenv("TWILIO_ACCOUNT_SID", "")
    auth_token = os.getenv("TWILIO_AUTH_TOKEN", "")
    if not account_sid or not auth_token:
        return None
    return Client(account_sid, auth_token)


def send_owner_sms(message):
    settings = load_settings()
    owner_phone = settings.get("owner_phone") or os.getenv("OWNER_PHONE", "")
    twilio_number = os.getenv("TWILIO_PHONE_NUMBER", "")
    client = get_twilio_client()
    if not client or not owner_phone or not twilio_number:
        return False

    try:
        client.messages.create(body=message, from_=twilio_number, to=owner_phone)
        return True
    except Exception as error:
        logger.warning("Failed to send owner SMS alert: %s", error)
        return False


def voice_say(target, text, settings):
    target.say(
        text,
        voice=settings.get("twilio_voice", "alice"),
        language=settings.get("language", "en-US"),
    )


def webhook_urls():
    settings = load_settings()
    base = settings.get("public_base_url", "").rstrip("/")
    if not base:
        return {"incoming_call": "", "incoming_sms": "", "call_status": ""}
    return {
        "incoming_call": f"{base}/incoming-call",
        "incoming_sms": f"{base}/incoming-sms",
        "call_status": f"{base}/call-status",
    }


def dashboard_payload():
    settings = load_settings()
    calls = list_calls()
    messages = list_messages()
    events = list_events()
    contacts = list_contacts()

    blocked_calls = sum(1 for item in calls if item.get("blocked"))
    blocked_messages = sum(1 for item in messages if item.get("blocked"))

    return {
        "status": "running",
        "settings": settings,
        "webhooks": webhook_urls(),
        "ai": {
            "provider": "free_local_ai",
            "reachable": True,
            "model": "local_rules_engine",
            "url": "http://localhost:5001",
        },
        "twilio": {
            "configured": bool(
                os.getenv("TWILIO_ACCOUNT_SID")
                and os.getenv("TWILIO_AUTH_TOKEN")
                and os.getenv("TWILIO_PHONE_NUMBER")
            ),
            "phone_number": os.getenv("TWILIO_PHONE_NUMBER", ""),
        },
        "stats": {
            "calls_total": len(calls),
            "messages_total": len(messages),
            "contacts_total": len(contacts),
            "blocked_calls": blocked_calls,
            "blocked_messages": blocked_messages,
            "emergencies": sum(1 for item in calls if item.get("emergency"))
            + sum(1 for item in messages if item.get("emergency")),
        },
        "calls": calls,
        "messages": messages,
        "contacts": contacts,
        "events": events,
    }


def shortcut_summary_payload():
    data = dashboard_payload()
    latest_call = data["calls"][0] if data["calls"] else None
    latest_message = data["messages"][0] if data["messages"] else None

    summary_lines = [
        f"Agent {'ON' if data['settings']['agent_enabled'] else 'OFF'}",
        f"Calls: {data['stats']['calls_total']}",
        f"Messages: {data['stats']['messages_total']}",
        f"Blocked: {data['stats']['blocked_calls'] + data['stats']['blocked_messages']}",
    ]

    if latest_call:
        summary_lines.append(
            f"Latest call: {latest_call.get('caller_name') or latest_call.get('caller_number')} ({latest_call.get('status')})"
        )
    if latest_message:
        summary_lines.append(
            f"Latest text: {latest_message.get('sender_name') or latest_message.get('sender_number')} ({latest_message.get('classification')})"
        )

    return {
        "ok": True,
        "agent_enabled": data["settings"]["agent_enabled"],
        "mode": data["settings"]["mode"],
        "summary_text": " | ".join(summary_lines),
        "latest_call": latest_call,
        "latest_message": latest_message,
        "stats": data["stats"],
    }


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/iphone")
def iphone():
    return render_template("iphone.html")


@app.route("/health")
def health():
    return jsonify({"status": "ok", "time": utc_now()})


@app.route("/api/data")
@app.route("/api/status")
def status():
    payload = dashboard_payload()
    return jsonify(
        {
            "message": "ARIA Flask backend is ready",
            "status": payload["status"],
            "mode": payload["settings"]["mode"],
            "agent_enabled": payload["settings"]["agent_enabled"],
            "stats": payload["stats"],
            "ai": payload["ai"],
            "twilio": payload["twilio"],
            "webhooks": payload["webhooks"],
        }
    )


@app.route("/api/dashboard")
def api_dashboard():
    return jsonify(dashboard_payload())


@app.route("/api/shortcut/status")
def api_shortcut_status():
    return jsonify(shortcut_summary_payload())


@app.route("/api/shortcut/summary")
def api_shortcut_summary():
    data = dashboard_payload()
    return jsonify(
        {
            "ok": True,
            "summary_text": shortcut_summary_payload()["summary_text"],
            "calls": data["calls"][:5],
            "messages": data["messages"][:5],
            "events": data["events"][:10],
        }
    )


@app.route("/api/shortcut/toggle", methods=["POST"])
def api_shortcut_toggle():
    data = request.get_json(silent=True) or request.form.to_dict() or {}
    enabled_value = data.get("enabled")
    if isinstance(enabled_value, str):
        enabled = enabled_value.lower() in {"true", "1", "on", "yes"}
    elif enabled_value is None:
        enabled = not load_settings()["agent_enabled"]
    else:
        enabled = bool(enabled_value)

    updated = save_settings(
        {
            "agent_enabled": enabled,
            "mode": "PHONE_MODE" if enabled else "OFFLINE",
        }
    )
    log_event(
        "info",
        "shortcut_toggle",
        f"Shortcut turned agent {'on' if enabled else 'off'}",
    )
    return jsonify(
        {
            "ok": True,
            "agent_enabled": updated["agent_enabled"],
            "mode": updated["mode"],
            "reply": f"ARIA is now {'on' if enabled else 'off'}.",
        }
    )


@app.route("/api/shortcut/command", methods=["POST"])
def api_shortcut_command():
    data = request.get_json(silent=True) or request.form.to_dict() or {}
    command = (data.get("command") or "").strip()
    if not command:
        return jsonify({"ok": False, "error": "Command is required."}), 400

    result = ask_agent(command, interaction_type="command")
    log_event("info", "shortcut_command", f"Shortcut command: {command}")

    lowered = command.lower()
    if "turn on" in lowered and "agent" in lowered:
        save_settings({"agent_enabled": True, "mode": "PHONE_MODE"})
    if "turn off" in lowered and "agent" in lowered:
        save_settings({"agent_enabled": False, "mode": "OFFLINE"})

    return jsonify({"ok": True, "result": result, "reply": result["reply"]})


@app.route("/api/settings", methods=["GET", "POST"])
def api_settings():
    if request.method == "GET":
        return jsonify(load_settings())

    data = request.get_json(silent=True) or {}
    updated = save_settings(data)
    log_event("info", "settings_saved", "Updated ARIA settings", data)
    return jsonify({"success": True, "settings": updated})


@app.route("/api/toggle-agent", methods=["POST"])
def toggle_agent():
    data = request.get_json(silent=True) or {}
    enabled = bool(data.get("enabled"))
    updated = save_settings(
        {
            "agent_enabled": enabled,
            "mode": "PHONE_MODE" if enabled else "OFFLINE",
        }
    )
    log_event(
        "info",
        "agent_toggled",
        f"Agent turned {'on' if enabled else 'off'}",
        {"enabled": enabled},
    )
    return jsonify({"success": True, "settings": updated})


@app.route("/api/contacts", methods=["GET", "POST"])
def api_contacts():
    if request.method == "GET":
        return jsonify(list_contacts())

    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    phone = (data.get("phone") or "").strip()
    category = (data.get("category") or "known").strip()
    notes = (data.get("notes") or "").strip()

    if not name or not phone:
        return jsonify({"success": False, "error": "Name and phone are required."}), 400

    add_contact(name, phone, category, notes)
    return jsonify({"success": True, "contacts": list_contacts()})


@app.route("/api/contacts/<int:contact_id>", methods=["DELETE"])
def api_delete_contact(contact_id):
    delete_contact(contact_id)
    return jsonify({"success": True, "contacts": list_contacts()})


@app.route("/api/calls")
def api_calls():
    return jsonify(list_calls())


@app.route("/api/messages")
def api_messages():
    return jsonify(list_messages())


@app.route("/api/stats")
def api_stats():
    payload = dashboard_payload()
    return jsonify(
        {
            "backend_online": True,
            "lm_connected": payload["ai"]["reachable"],
            "twilio_configured": payload["twilio"]["configured"],
            "calls_total": payload["stats"]["calls_total"],
            "messages_total": payload["stats"]["messages_total"],
            "blocked_total": payload["stats"]["blocked_calls"]
            + payload["stats"]["blocked_messages"],
        }
    )


@app.route("/api/webhooks")
def api_webhooks():
    return jsonify(webhook_urls())


@app.route("/api/test-ai", methods=["POST"])
def api_test_ai():
    data = request.get_json(silent=True) or {}
    message = data.get("message", "")
    interaction_type = data.get("type", "command")
    result = ask_agent(message, interaction_type=interaction_type)
    log_event(
        "info",
        "ai_test",
        f"Manual {interaction_type} test completed",
        {"message": message, "result": result},
    )
    return jsonify({"success": True, "result": result})


@app.route("/ask", methods=["POST"])
@app.route("/api/chat", methods=["POST"])
def api_chat():
    data = request.get_json(silent=True) or request.form.to_dict() or {}
    message = (data.get("message") or "").strip()
    if not message:
        return jsonify({"success": False, "error": "Message is required."}), 400

    result = ask_agent(message, interaction_type="command")
    log_event("info", "dashboard_command", f"Processed dashboard command: {message}")

    lowered = message.lower()
    if "turn on" in lowered and "agent" in lowered:
        save_settings({"agent_enabled": True, "mode": "PHONE_MODE"})
    if "turn off" in lowered and "agent" in lowered:
        save_settings({"agent_enabled": False, "mode": "OFFLINE"})

    return jsonify({"success": True, "response": result})


@app.route("/incoming-call", methods=["POST"])
def incoming_call():
    settings = load_settings()
    caller_number = request.form.get("From", "Unknown")
    call_sid = request.form.get("CallSid", f"call-{datetime.utcnow().timestamp()}")
    contact = find_contact(caller_number)

    create_call_session(
        call_sid,
        caller_number,
        caller_name=contact["name"] if contact else "",
        known_contact=bool(contact),
    )

    response = VoiceResponse()

    if not settings["agent_enabled"]:
        update_call(call_sid, status="agent_off")
        log_event(
            "warning",
            "call_received",
            f"Call received from {caller_number} while agent was off",
        )
        voice_say(
            response,
            f"{settings['agent_name']} is currently offline. Please call again later or send a text.",
            settings,
        )
        response.hangup()
        return Response(str(response), mimetype="text/xml")

    if contact and contact["category"] == "blocked":
        update_call(call_sid, status="blocked_contact", blocked=1)
        log_event(
            "info", "call_blocked", f"Blocked saved blocked contact {caller_number}"
        )
        voice_say(response, "This number is blocked. Goodbye.", settings)
        response.hangup()
        return Response(str(response), mimetype="text/xml")

    if settings["block_unknown_callers"] and not contact:
        update_call(call_sid, status="blocked_unknown", blocked=1)
        log_event("info", "call_blocked", f"Blocked unknown caller {caller_number}")
        voice_say(
            response,
            "This number is not approved for live calls. Goodbye.",
            settings,
        )
        response.hangup()
        return Response(str(response), mimetype="text/xml")

    greeting = (
        f"Hello, this is {settings['agent_name']}, the AI assistant for "
        f"{settings['user_name']}. Please tell me your name and why you are calling."
    )
    gather = Gather(input="speech", action="/handle-speech", method="POST", timeout=5)
    voice_say(gather, greeting, settings)
    response.append(gather)
    voice_say(
        response,
        "I did not hear anything. Please leave a message after the tone, then press pound.",
        settings,
    )
    response.record(
        action="/recording-complete", method="POST", timeout=5, finish_on_key="#"
    )
    response.hangup()

    update_call(call_sid, status="screening")
    log_event("info", "call_screening", f"Screening call from {caller_number}")
    return Response(str(response), mimetype="text/xml")


@app.route("/handle-speech", methods=["POST"])
def handle_speech():
    settings = load_settings()
    speech_result = (request.form.get("SpeechResult") or "").strip()
    caller_number = request.form.get("From", "Unknown")
    call_sid = request.form.get("CallSid", "")
    contact = find_contact(caller_number)

    response = VoiceResponse()

    if not speech_result:
        voice_say(response, "I did not catch that. Goodbye.", settings)
        response.hangup()
        return Response(str(response), mimetype="text/xml")

    call = get_call_by_sid(call_sid)
    transcript = call.get("transcript", "") if call else ""
    append_call_turn(call_sid, "caller", speech_result)

    result = ask_agent(
        speech_result,
        interaction_type="call",
        contact=contact,
        transcript=transcript,
    )
    append_call_turn(call_sid, settings["agent_name"], result["reply"])
    update_call(
        call_sid,
        ai_last_reply=result["reply"],
        ai_summary=result["summary"],
        emergency=1 if result["is_emergency"] else 0,
        spam=1 if result["is_spam"] else 0,
        blocked=1 if result["should_block"] else 0,
    )

    if result["is_emergency"] and settings["notify_on_emergency"]:
        send_owner_sms(
            f"ARIA alert: possible emergency call from {caller_number}. Summary: {result['summary']}"
        )

    if result["action"] in {"block", "end", "ignore"}:
        update_call(call_sid, status=result["classification"])
        voice_say(response, result["reply"] or "Goodbye.", settings)
        response.hangup()
        return Response(str(response), mimetype="text/xml")

    if result["action"] == "take_message":
        update_call(call_sid, status="message_taken")
        voice_say(response, result["reply"], settings)
        voice_say(
            response,
            "Please leave your message after the tone, then press pound.",
            settings,
        )
        response.record(
            action="/recording-complete", method="POST", timeout=5, finish_on_key="#"
        )
        response.hangup()
        return Response(str(response), mimetype="text/xml")

    update_call(call_sid, status="in_progress")
    voice_say(response, result["reply"], settings)
    follow_up = Gather(
        input="speech", action="/handle-speech", method="POST", timeout=5
    )
    voice_say(
        follow_up, "Is there anything else you want me to save for the owner?", settings
    )
    response.append(follow_up)
    voice_say(response, "Thank you. Goodbye.", settings)
    response.hangup()
    return Response(str(response), mimetype="text/xml")


@app.route("/recording-complete", methods=["POST"])
def recording_complete():
    settings = load_settings()
    call_sid = request.form.get("CallSid", "")
    recording_url = request.form.get("RecordingUrl", "")
    if call_sid and recording_url:
        update_call(call_sid, recording_url=recording_url, status="recording_saved")
        log_event(
            "info",
            "recording_saved",
            f"Saved recording for call {call_sid}",
            {"recording_url": recording_url},
        )

    response = VoiceResponse()
    voice_say(response, "Your message has been saved. Goodbye.", settings)
    response.hangup()
    return Response(str(response), mimetype="text/xml")


@app.route("/call-status", methods=["POST"])
def call_status():
    call_sid = request.form.get("CallSid", "")
    status = request.form.get("CallStatus", "completed")
    if call_sid:
        update_call(call_sid, status=status, ended_at=utc_now())
    return Response("", status=200)


@app.route("/incoming-sms", methods=["POST"])
def incoming_sms():
    settings = load_settings()
    sender_number = request.form.get("From", "Unknown")
    message_sid = request.form.get("MessageSid", f"msg-{datetime.utcnow().timestamp()}")
    body = (request.form.get("Body") or "").strip()
    contact = find_contact(sender_number)

    if not settings["agent_enabled"]:
        save_message(
            message_sid,
            sender_number,
            body,
            sender_name=contact["name"] if contact else "",
            classification="stored_only",
        )
        log_event(
            "info", "sms_saved", f"Stored SMS from {sender_number} while agent was off"
        )
        return Response(str(MessagingResponse()), mimetype="text/xml")

    if contact and contact["category"] == "blocked":
        save_message(
            message_sid,
            sender_number,
            body,
            sender_name=contact["name"] if contact else "",
            classification="blocked",
            blocked=True,
        )
        log_event(
            "info", "sms_blocked", f"Blocked SMS from blocked contact {sender_number}"
        )
        return Response(str(MessagingResponse()), mimetype="text/xml")

    result = ask_agent(body, interaction_type="sms", contact=contact)
    save_message(
        message_sid,
        sender_number,
        body,
        sender_name=contact["name"] if contact else "",
        ai_reply=result["reply"],
        classification=result["classification"],
        blocked=result["should_block"],
        emergency=result["is_emergency"],
    )

    if result["is_emergency"] and settings["notify_on_emergency"]:
        send_owner_sms(
            f"ARIA alert: urgent SMS from {sender_number}. Summary: {result['summary']}"
        )

    log_event(
        "info",
        "sms_processed",
        f"Processed SMS from {sender_number}",
        {"classification": result["classification"]},
    )

    response = MessagingResponse()
    if settings["auto_reply_sms"] and result["reply"] and not result["should_block"]:
        response.message(result["reply"])
    return Response(str(response), mimetype="text/xml")


init_db()


if __name__ == "__main__":
    log_event("info", "startup", "ARIA main.py server starting")
    print("=" * 60)
    print("ARIA Personal Phone Agent")
    print("Dashboard: http://127.0.0.1:5000")
    print("Twilio voice webhook: /incoming-call")
    print("Twilio sms webhook: /incoming-sms")
    print("=" * 60)
    app.run(debug=True, host="0.0.0.0", port=5000, threaded=True)
