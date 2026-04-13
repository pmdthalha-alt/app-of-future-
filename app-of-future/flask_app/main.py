import json
import logging
import os
import re
import sqlite3
import tempfile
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
    DB_PATH = Path(tempfile.gettempdir()) / "aria_main.db"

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
    "personality_profile": {
        "tone": "casual",
        "concise": True,
        "allow_slang": True,
        "avoid_robotic": True,
        "style_notes": "Sound like Mohammed: casual, direct, warm, and natural.",
    },
    "decision_engine": {
        "auto_reply_chat": True,
        "auto_reply_sms": True,
        "auto_reply_email": False,
        "auto_reply_call": True,
        "urgent_always_notify": True,
        "human_override_on_urgent": True,
    },
    "privacy": {
        "local_only_mode": True,
        "external_ai_enabled": False,
    },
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
    db_target = DB_PATH

    if isinstance(DB_PATH, Path):
        DB_PATH.parent.mkdir(parents=True, exist_ok=True)
        db_target = str(DB_PATH)
    elif isinstance(DB_PATH, str) and DB_PATH not in {"", ":memory:"}:
        db_path = Path(DB_PATH)
        db_path.parent.mkdir(parents=True, exist_ok=True)
        db_target = str(db_path)

    connection = sqlite3.connect(db_target, timeout=10)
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

            CREATE TABLE IF NOT EXISTS email_messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                email_id TEXT UNIQUE,
                sender_email TEXT NOT NULL,
                sender_name TEXT NOT NULL DEFAULT '',
                subject TEXT NOT NULL DEFAULT '',
                body TEXT NOT NULL,
                ai_reply TEXT NOT NULL DEFAULT '',
                classification TEXT NOT NULL DEFAULT 'unknown',
                blocked INTEGER NOT NULL DEFAULT 0,
                emergency INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS memory_entries (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                channel TEXT NOT NULL,
                direction TEXT NOT NULL,
                participant TEXT NOT NULL,
                subject TEXT NOT NULL DEFAULT '',
                content TEXT NOT NULL,
                intent TEXT NOT NULL DEFAULT 'general',
                classification TEXT NOT NULL DEFAULT 'normal',
                action TEXT NOT NULL DEFAULT 'end',
                reply TEXT NOT NULL DEFAULT '',
                meta_json TEXT NOT NULL DEFAULT '{}',
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS decision_feedback (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                participant TEXT NOT NULL,
                channel TEXT NOT NULL,
                preference_key TEXT NOT NULL,
                preference_value TEXT NOT NULL,
                weight REAL NOT NULL DEFAULT 1.0,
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


def save_email_message(
    email_id,
    sender_email,
    body,
    sender_name="",
    subject="",
    ai_reply="",
    classification="unknown",
    blocked=False,
    emergency=False,
):
    execute(
        """
        INSERT OR REPLACE INTO email_messages (
            id, email_id, sender_email, sender_name, subject, body,
            ai_reply, classification, blocked, emergency, created_at
        )
        VALUES (
            COALESCE((SELECT id FROM email_messages WHERE email_id = ?), NULL),
            ?, ?, ?, ?, ?, ?, ?, ?, ?, COALESCE((SELECT created_at FROM email_messages WHERE email_id = ?), ?)
        )
        """,
        (
            email_id,
            email_id,
            sender_email,
            sender_name,
            subject,
            body,
            ai_reply,
            classification,
            1 if blocked else 0,
            1 if emergency else 0,
            email_id,
            utc_now(),
        ),
        commit=True,
    )


def list_email_messages(limit=9999):
    rows = execute(
        """
        SELECT *
        FROM email_messages
        ORDER BY created_at DESC
        LIMIT ?
        """,
        (limit,),
        fetchall=True,
    )
    return [dict(row) for row in rows]


def save_memory_entry(
    channel,
    direction,
    participant,
    content,
    subject="",
    intent="general",
    classification="normal",
    action="end",
    reply="",
    meta=None,
):
    execute(
        """
        INSERT INTO memory_entries (
            channel, direction, participant, subject, content, intent,
            classification, action, reply, meta_json, created_at
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            channel,
            direction,
            participant or "unknown",
            subject or "",
            content or "",
            intent or "general",
            classification or "normal",
            action or "end",
            reply or "",
            json_dumps(meta or {}),
            utc_now(),
        ),
        commit=True,
    )


def list_memory_entries(limit=200, participant=None, channel=None):
    query = """
        SELECT *
        FROM memory_entries
    """
    clauses = []
    params = []

    if participant:
        clauses.append("participant = ?")
        params.append(participant)
    if channel:
        clauses.append("channel = ?")
        params.append(channel)

    if clauses:
        query += " WHERE " + " AND ".join(clauses)

    query += " ORDER BY created_at DESC LIMIT ?"
    params.append(limit)

    rows = execute(query, tuple(params), fetchall=True)
    items = []
    for row in rows:
        item = dict(row)
        try:
            item["meta"] = json.loads(item.get("meta_json") or "{}")
        except json.JSONDecodeError:
            item["meta"] = {}
        items.append(item)
    return items


def save_decision_feedback(
    participant,
    channel,
    preference_key,
    preference_value,
    weight=1.0,
):
    execute(
        """
        INSERT INTO decision_feedback (
            participant, channel, preference_key, preference_value, weight, created_at
        )
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (
            participant or "unknown",
            channel or "general",
            preference_key or "style",
            preference_value or "",
            float(weight or 1.0),
            utc_now(),
        ),
        commit=True,
    )


def list_decision_feedback(limit=100, participant=None):
    query = """
        SELECT *
        FROM decision_feedback
    """
    params = []
    if participant:
        query += " WHERE participant = ?"
        params.append(participant)
    query += " ORDER BY created_at DESC LIMIT ?"
    params.append(limit)
    rows = execute(query, tuple(params), fetchall=True)
    return [dict(row) for row in rows]


def summarize_recent_memory(participant=None, limit=8):
    entries = list_memory_entries(limit=limit, participant=participant)
    if not entries:
        return "No recent memory."
    lines = []
    for item in reversed(entries):
        channel = (item.get("channel") or "chat").upper()
        direction = item.get("direction") or "incoming"
        snippet = (item.get("content") or "").strip().replace("\n", " ")
        if len(snippet) > 96:
            snippet = snippet[:93] + "..."
        lines.append(f"{channel} {direction}: {snippet}")
    return "\n".join(lines)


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


def unified_timeline(calls, messages, emails, events, limit=40):
    feed = []

    for call in calls:
        feed.append(
            {
                "channel": "call",
                "timestamp": call.get("started_at") or "",
                "title": call.get("caller_name") or call.get("caller_number") or "Call",
                "summary": call.get("ai_summary")
                or (call.get("transcript") or "No transcript yet.")[:240],
                "classification": call.get("status") or "received",
                "blocked": bool(call.get("blocked")),
            }
        )

    for message in messages:
        feed.append(
            {
                "channel": "sms",
                "timestamp": message.get("created_at") or "",
                "title": message.get("sender_name")
                or message.get("sender_number")
                or "Message",
                "summary": message.get("ai_reply") or (message.get("body") or "")[:240],
                "classification": message.get("classification") or "unknown",
                "blocked": bool(message.get("blocked")),
            }
        )

    for email in emails:
        subject = (email.get("subject") or "").strip()
        sender = email.get("sender_name") or email.get("sender_email") or "Email"
        feed.append(
            {
                "channel": "email",
                "timestamp": email.get("created_at") or "",
                "title": f"{sender} - {subject}" if subject else sender,
                "summary": email.get("ai_reply") or (email.get("body") or "")[:240],
                "classification": email.get("classification") or "unknown",
                "blocked": bool(email.get("blocked")),
            }
        )

    for event in events:
        feed.append(
            {
                "channel": "system",
                "timestamp": event.get("created_at") or "",
                "title": event.get("event_type") or "event",
                "summary": event.get("message") or "",
                "classification": event.get("level") or "info",
                "blocked": False,
            }
        )

    feed.sort(key=lambda item: item.get("timestamp") or "", reverse=True)
    return feed[:limit]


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


def apply_personality_style(reply, settings, channel="chat", contact_name=""):
    text = (reply or "").strip()
    if not text:
        return text

    profile = settings.get("personality_profile", {})
    tone = (profile.get("tone") or "casual").lower()
    concise = bool(profile.get("concise", True))
    allow_slang = bool(profile.get("allow_slang", True))
    avoid_robotic = bool(profile.get("avoid_robotic", True))

    if avoid_robotic:
        replacements = {
            "I will": "I'll",
            "I have": "I've",
            "do not": "don't",
            "cannot": "can't",
            "I am": "I'm",
            "Thank you.": "Thanks.",
        }
        for old, new in replacements.items():
            text = text.replace(old, new)

    if concise:
        sentences = [part.strip() for part in re.split(r"(?<=[.!?])\s+", text) if part.strip()]
        if len(sentences) > 2:
            text = " ".join(sentences[:2])
        if len(text) > 180:
            text = text[:177].rstrip() + "..."

    if tone == "casual" and allow_slang and channel in {"sms", "chat", "command"}:
        if "message received" in text.lower():
            text = "Got it. I saved your message."
        elif "i'll make sure" in text.lower():
            text = text.replace("I'll make sure", "Got you, I'll make sure")

    if contact_name and channel in {"sms", "chat"} and not text.lower().startswith("hey "):
        text = f"Hey {contact_name}, {text[0].lower() + text[1:]}" if len(text) > 1 else text

    return text


def should_auto_respond(channel, settings):
    decision = settings.get("decision_engine", {})
    mapping = {
        "chat": decision.get("auto_reply_chat", True),
        "command": decision.get("auto_reply_chat", True),
        "sms": decision.get("auto_reply_sms", True),
        "email": decision.get("auto_reply_email", False),
        "call": decision.get("auto_reply_call", True),
        "notification": decision.get("auto_reply_chat", False),
    }
    return bool(mapping.get(channel, True))


def enrich_agent_result(result, settings, channel, contact=None):
    enriched = dict(result or {})
    contact_name = contact.get("name") if contact else ""
    enriched["reply"] = apply_personality_style(
        enriched.get("reply", ""),
        settings=settings,
        channel=channel,
        contact_name=contact_name,
    )

    if not should_auto_respond(channel, settings):
        enriched["auto_respond"] = False
        enriched["action"] = "review"
    else:
        enriched["auto_respond"] = True

    if enriched.get("classification") == "urgent" and settings.get("decision_engine", {}).get(
        "human_override_on_urgent", True
    ):
        enriched["auto_respond"] = False
        enriched["action"] = "review_urgent"

    return enriched


def process_communication_event(
    channel,
    participant,
    content,
    subject="",
    external_id="",
    sender_name="",
    contact=None,
    metadata=None,
):
    interaction_type = "command"
    if channel == "sms":
        interaction_type = "sms"
    elif channel == "call":
        interaction_type = "call"

    participant_display = participant or "unknown"
    incoming_text = (content or "").strip()
    if subject:
        incoming_text = f"Subject: {subject}\n{incoming_text}".strip()

    result = ask_agent(
        incoming_text,
        interaction_type=interaction_type,
        contact=contact,
        transcript=summarize_recent_memory(participant=participant_display, limit=6),
    )

    save_memory_entry(
        channel=channel,
        direction="incoming",
        participant=participant_display,
        subject=subject,
        content=content,
        intent=result.get("caller_intent", "general"),
        classification=result.get("classification", "normal"),
        action=result.get("action", "end"),
        reply=result.get("reply", ""),
        meta={
            "external_id": external_id,
            "sender_name": sender_name,
            "metadata": metadata or {},
        },
    )

    if result.get("reply"):
        save_memory_entry(
            channel=channel,
            direction="outgoing",
            participant=participant_display,
            subject=subject,
            content=result.get("reply", ""),
            intent=result.get("caller_intent", "general"),
            classification=result.get("classification", "normal"),
            action=result.get("action", "end"),
            reply=result.get("reply", ""),
            meta={"generated_by": "aria"},
        )

    return result


def ask_agent(user_text, interaction_type="command", contact=None, transcript=""):
    settings = load_settings()
    contact_phone = contact.get("phone") if contact else ""
    contact_name = contact.get("name") if contact else ""
    channel = {
        "command": "command",
        "sms": "sms",
        "call": "call",
    }.get(interaction_type, "chat")
    external_mode = os.getenv("ARIA_EXTERNAL_AI_MODE", "0").lower() in {
        "1",
        "true",
        "yes",
        "on",
    }

    # Default path: local/offline AI only (fast and no paid dependencies).
    try:
        from custom_free_ai import process_ai_request as process_custom_free_ai

        result = process_custom_free_ai(
            message=user_text,
            interaction_type=interaction_type,
            known_contact=bool(contact),
            contact_name=contact_name,
            user_name=settings.get("user_name", "Mohammed"),
            agent_name=settings.get("agent_name", "ARIA"),
            phone_number=contact_phone,
        )
        return enrich_agent_result(result, settings, channel, contact=contact)
    except ImportError:
        pass
    except Exception as error:
        logger.warning("custom_free_ai failed, falling back: %s", error)

    try:
        from free_ai_api import process_ai_request

        result = process_ai_request(
            message=user_text,
            interaction_type=interaction_type,
            known_contact=bool(contact),
            contact_name=contact_name,
            user_name=settings.get("user_name", "Mohammed"),
            agent_name=settings.get("agent_name", "ARIA"),
        )
        return enrich_agent_result(result, settings, channel, contact=contact)
    except ImportError:
        pass
    except Exception as error:
        logger.warning("free_ai_api failed, falling back: %s", error)

    # Optional path: external connectors (only when explicitly enabled).
    if external_mode:
        try:
            from custom_ai import get_ai_response

            result = get_ai_response(
                message=user_text,
                interaction_type=interaction_type,
                known_contact=bool(contact),
                contact_name=contact_name,
                user_name=settings.get("user_name", "Mohammed"),
                agent_name=settings.get("agent_name", "ARIA"),
            )
            return enrich_agent_result(result, settings, channel, contact=contact)
        except ImportError:
            pass
        except Exception as error:
            logger.warning("custom_ai failed while external mode enabled: %s", error)

    # Final fallback: rule-based
    return enrich_agent_result(
        {
        "reply": "Message saved.",
        "action": "end",
        "summary": user_text[:120],
        "classification": "normal",
        "is_emergency": False,
        "is_spam": False,
        "caller_intent": "general",
        "should_block": False,
        "provider": "fallback",
        },
        settings,
        channel,
        contact=contact,
    )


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
    emails = list_email_messages()
    memory = list_memory_entries(limit=500)
    events = list_events()
    contacts = list_contacts()

    blocked_calls = sum(1 for item in calls if item.get("blocked"))
    blocked_messages = sum(1 for item in messages if item.get("blocked"))
    blocked_emails = sum(1 for item in emails if item.get("blocked"))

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
            "emails_total": len(emails),
            "memory_total": len(memory),
            "contacts_total": len(contacts),
            "blocked_calls": blocked_calls,
            "blocked_messages": blocked_messages,
            "blocked_emails": blocked_emails,
            "emergencies": sum(1 for item in calls if item.get("emergency"))
            + sum(1 for item in messages if item.get("emergency"))
            + sum(1 for item in emails if item.get("emergency")),
        },
        "calls": calls,
        "messages": messages,
        "emails": emails,
        "memory": memory[:120],
        "contacts": contacts,
        "events": events,
        "timeline": unified_timeline(calls, messages, emails, events),
    }


def shortcut_summary_payload():
    data = dashboard_payload()
    latest_call = data["calls"][0] if data["calls"] else None
    latest_message = data["messages"][0] if data["messages"] else None

    summary_lines = [
        f"Agent {'ON' if data['settings']['agent_enabled'] else 'OFF'}",
        f"Calls: {data['stats']['calls_total']}",
        f"Messages: {data['stats']['messages_total']}",
        f"Emails: {data['stats']['emails_total']}",
        f"Blocked: {data['stats']['blocked_calls'] + data['stats']['blocked_messages'] + data['stats']['blocked_emails']}",
    ]

    if latest_call:
        summary_lines.append(
            f"Latest call: {latest_call.get('caller_name') or latest_call.get('caller_number')} ({latest_call.get('status')})"
        )
    if latest_message:
        summary_lines.append(
            f"Latest text: {latest_message.get('sender_name') or latest_message.get('sender_number')} ({latest_message.get('classification')})"
        )
    latest_email = data["emails"][0] if data["emails"] else None
    if latest_email:
        summary_lines.append(
            f"Latest email: {latest_email.get('sender_name') or latest_email.get('sender_email')} ({latest_email.get('classification')})"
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

    result = process_communication_event(
        channel="command",
        participant="shortcut",
        content=command,
        subject="shortcut_command",
        metadata={"source": "shortcut"},
    )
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


@app.route("/api/events")
def api_events():
    return jsonify(list_events())


@app.route("/api/emails", methods=["GET", "POST"])
def api_emails():
    if request.method == "GET":
        return jsonify(list_email_messages())

    data = request.get_json(silent=True) or request.form.to_dict() or {}
    sender_email = (data.get("sender_email") or data.get("from") or "").strip()
    sender_name = (data.get("sender_name") or "").strip()
    subject = (data.get("subject") or "").strip()
    body = (data.get("body") or data.get("message") or "").strip()
    email_id = (data.get("email_id") or "").strip() or f"email-{datetime.utcnow().timestamp()}"

    if not sender_email:
        return jsonify({"success": False, "error": "sender_email is required"}), 400
    if not body and not subject:
        return jsonify({"success": False, "error": "Email body or subject is required"}), 400

    result = process_communication_event(
        channel="email",
        participant=sender_email,
        content=body,
        subject=subject,
        external_id=email_id,
        sender_name=sender_name,
        metadata={"source": "api_emails_legacy"},
    )

    save_email_message(
        email_id=email_id,
        sender_email=sender_email,
        sender_name=sender_name,
        subject=subject,
        body=body,
        ai_reply=result.get("reply", ""),
        classification=result.get("classification", "normal"),
        blocked=bool(result.get("should_block", False)),
        emergency=bool(result.get("is_emergency", False)),
    )

    log_event(
        "info",
        "email_processed",
        f"Processed email from {sender_email}",
        {"subject": subject, "classification": result.get("classification", "normal")},
    )

    return jsonify({"success": True, "result": result})


@app.route("/api/communications/overview")
def api_communications_overview():
    payload = dashboard_payload()
    return jsonify(
        {
            "ok": True,
            "stats": payload["stats"],
            "settings": {
                "agent_enabled": payload["settings"]["agent_enabled"],
                "mode": payload["settings"]["mode"],
                "user_name": payload["settings"]["user_name"],
                "agent_name": payload["settings"]["agent_name"],
            },
            "timeline": payload["timeline"][:40],
            "latest": {
                "call": payload["calls"][0] if payload["calls"] else None,
                "sms": payload["messages"][0] if payload["messages"] else None,
                "email": payload["emails"][0] if payload["emails"] else None,
                "event": payload["events"][0] if payload["events"] else None,
            },
        }
    )


@app.route("/api/v1/health")
def api_v1_health():
    settings = load_settings()
    return jsonify(
        {
            "ok": True,
            "service": "personal-autonomous-ai-communication-assistant",
            "time": utc_now(),
            "agent_enabled": bool(settings.get("agent_enabled")),
            "local_only_mode": bool(settings.get("privacy", {}).get("local_only_mode", True)),
        }
    )


@app.route("/api/v1/settings", methods=["GET", "POST"])
def api_v1_settings():
    if request.method == "GET":
        return jsonify({"ok": True, "settings": load_settings()})

    updates = request.get_json(silent=True) or {}
    updated = save_settings(updates)
    log_event("info", "settings_saved_v1", "Updated v1 settings", updates)
    return jsonify({"ok": True, "settings": updated})


@app.route("/api/v1/personality", methods=["GET", "POST"])
def api_v1_personality():
    settings = load_settings()
    if request.method == "GET":
        return jsonify({"ok": True, "personality_profile": settings.get("personality_profile", {})})

    data = request.get_json(silent=True) or {}
    profile = recursive_merge(settings.get("personality_profile", {}), data)
    updated = save_settings({"personality_profile": profile})
    log_event("info", "personality_updated", "Updated personality profile", profile)
    return jsonify({"ok": True, "personality_profile": updated.get("personality_profile", {})})


@app.route("/api/v1/decision-engine", methods=["GET", "POST"])
def api_v1_decision_engine():
    settings = load_settings()
    if request.method == "GET":
        return jsonify({"ok": True, "decision_engine": settings.get("decision_engine", {})})

    data = request.get_json(silent=True) or {}
    profile = recursive_merge(settings.get("decision_engine", {}), data)
    updated = save_settings({"decision_engine": profile})
    log_event("info", "decision_engine_updated", "Updated decision engine profile", profile)
    return jsonify({"ok": True, "decision_engine": updated.get("decision_engine", {})})


@app.route("/api/v1/memory")
def api_v1_memory():
    participant = (request.args.get("participant") or "").strip() or None
    channel = (request.args.get("channel") or "").strip() or None
    limit = max(1, min(int(request.args.get("limit", 120)), 500))
    items = list_memory_entries(limit=limit, participant=participant, channel=channel)
    return jsonify({"ok": True, "items": items, "count": len(items)})


@app.route("/api/v1/feedback", methods=["GET", "POST"])
def api_v1_feedback():
    if request.method == "GET":
        participant = (request.args.get("participant") or "").strip() or None
        limit = max(1, min(int(request.args.get("limit", 100)), 500))
        return jsonify(
            {
                "ok": True,
                "items": list_decision_feedback(limit=limit, participant=participant),
            }
        )

    data = request.get_json(silent=True) or {}
    participant = (data.get("participant") or "unknown").strip()
    channel = (data.get("channel") or "general").strip()
    preference_key = (data.get("preference_key") or "style").strip()
    preference_value = (data.get("preference_value") or "").strip()
    weight = data.get("weight", 1.0)
    if not preference_value:
        return jsonify({"ok": False, "error": "preference_value is required"}), 400

    save_decision_feedback(
        participant=participant,
        channel=channel,
        preference_key=preference_key,
        preference_value=preference_value,
        weight=weight,
    )
    log_event(
        "info",
        "feedback_saved",
        f"Saved decision feedback for {participant}",
        {
            "channel": channel,
            "preference_key": preference_key,
            "preference_value": preference_value,
        },
    )
    return jsonify({"ok": True})


@app.route("/api/v1/command", methods=["POST"])
def api_v1_command():
    data = request.get_json(silent=True) or request.form.to_dict() or {}
    command = (data.get("command") or data.get("message") or "").strip()
    if not command:
        return jsonify({"ok": False, "error": "command is required"}), 400

    result = process_communication_event(
        channel="command",
        participant=data.get("participant") or "owner",
        content=command,
        subject="manual_command",
        metadata={"source": "api_v1_command"},
    )
    log_event("info", "command_v1", f"Processed v1 command: {command[:80]}")
    return jsonify({"ok": True, "result": result})


@app.route("/api/v1/inbox", methods=["POST"])
def api_v1_inbox():
    data = request.get_json(silent=True) or request.form.to_dict() or {}
    channel = (data.get("channel") or "chat").strip().lower()
    participant = (data.get("participant") or data.get("from") or "unknown").strip()
    content = (data.get("content") or data.get("message") or data.get("body") or "").strip()
    subject = (data.get("subject") or "").strip()
    external_id = (data.get("external_id") or "").strip() or f"{channel}-{datetime.utcnow().timestamp()}"
    sender_name = (data.get("sender_name") or "").strip()
    metadata = data.get("metadata") if isinstance(data.get("metadata"), dict) else {}

    if channel not in {"chat", "command", "sms", "email", "call", "notification"}:
        return jsonify({"ok": False, "error": "Unsupported channel"}), 400
    if not content:
        return jsonify({"ok": False, "error": "content is required"}), 400

    contact = find_contact(participant) if channel in {"sms", "call"} else None
    result = process_communication_event(
        channel=channel,
        participant=participant,
        content=content,
        subject=subject,
        external_id=external_id,
        sender_name=sender_name,
        contact=contact,
        metadata=metadata,
    )

    if channel == "sms":
        save_message(
            message_sid=external_id,
            sender_number=participant,
            body=content,
            sender_name=sender_name or (contact.get("name") if contact else ""),
            ai_reply=result.get("reply", ""),
            classification=result.get("classification", "normal"),
            blocked=bool(result.get("should_block", False)),
            emergency=bool(result.get("is_emergency", False)),
        )
    elif channel == "email":
        save_email_message(
            email_id=external_id,
            sender_email=participant,
            body=content,
            sender_name=sender_name,
            subject=subject,
            ai_reply=result.get("reply", ""),
            classification=result.get("classification", "normal"),
            blocked=bool(result.get("should_block", False)),
            emergency=bool(result.get("is_emergency", False)),
        )
    elif channel == "call":
        create_call_session(
            call_sid=external_id,
            caller_number=participant,
            caller_name=sender_name or (contact.get("name") if contact else ""),
            known_contact=bool(contact),
        )
        append_call_turn(external_id, "caller", content)
        append_call_turn(
            external_id,
            load_settings().get("agent_name", "ARIA"),
            result.get("reply", ""),
        )
        update_call(
            external_id,
            ai_last_reply=result.get("reply", ""),
            ai_summary=result.get("summary", ""),
            emergency=1 if result.get("is_emergency") else 0,
            spam=1 if result.get("is_spam") else 0,
            blocked=1 if result.get("should_block") else 0,
            status=result.get("classification", "received"),
        )

    log_event(
        "info",
        "inbox_v1_processed",
        f"Processed {channel} event from {participant}",
        {"channel": channel, "participant": participant, "external_id": external_id},
    )
    return jsonify({"ok": True, "result": result})


@app.route("/api/v1/overview")
def api_v1_overview():
    payload = dashboard_payload()
    return jsonify(
        {
            "ok": True,
            "core": {
                "project_title": "Personal Autonomous AI Communication Assistant",
                "objective": "Behave like the owner across chat, calls, SMS, and email with memory and personality.",
                "local_processing": payload["settings"].get("privacy", {}).get("local_only_mode", True),
            },
            "settings": payload["settings"],
            "stats": payload["stats"],
            "timeline": payload["timeline"][:60],
            "memory_count": len(payload.get("memory", [])),
            "api": {
                "ingest": "/api/v1/inbox",
                "command": "/api/v1/command",
                "overview": "/api/v1/overview",
                "personality": "/api/v1/personality",
                "decision_engine": "/api/v1/decision-engine",
                "memory": "/api/v1/memory",
            },
        }
    )


@app.route("/api/v1/contacts", methods=["GET", "POST"])
def api_v1_contacts():
    if request.method == "GET":
        return jsonify({"ok": True, "contacts": list_contacts()})

    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    phone = (data.get("phone") or "").strip()
    category = (data.get("category") or "known").strip()
    notes = (data.get("notes") or "").strip()
    if not name or not phone:
        return jsonify({"ok": False, "error": "name and phone are required"}), 400
    add_contact(name=name, phone=phone, category=category, notes=notes)
    return jsonify({"ok": True, "contacts": list_contacts()})


@app.route("/api/v1/contacts/<int:contact_id>", methods=["DELETE"])
def api_v1_contacts_delete(contact_id):
    delete_contact(contact_id)
    return jsonify({"ok": True, "contacts": list_contacts()})


@app.route("/api/v1/voice/options")
def api_v1_voice_options():
    settings = load_settings()
    return jsonify(
        {
            "ok": True,
            "browser_voice_supported": True,
            "language": settings.get("language", "en-US"),
            "twilio_voice": settings.get("twilio_voice", "alice"),
            "web_voice_hint": "Use iPhone Safari or Chrome for best speech recognition support.",
        }
    )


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
            "emails_total": payload["stats"]["emails_total"],
            "memory_total": payload["stats"]["memory_total"],
            "blocked_total": payload["stats"]["blocked_calls"]
            + payload["stats"]["blocked_messages"]
            + payload["stats"]["blocked_emails"],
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
    channel = "command" if interaction_type == "command" else interaction_type
    result = process_communication_event(
        channel=channel,
        participant=data.get("participant") or "test-user",
        content=message,
        subject="manual_test",
        metadata={"source": "api_test_ai"},
    )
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

    result = process_communication_event(
        channel="command",
        participant=data.get("participant") or "owner",
        content=message,
        subject="chat",
        metadata={"source": "api_chat"},
    )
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
