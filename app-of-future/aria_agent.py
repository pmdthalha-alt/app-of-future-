#!/usr/bin/env python3
"""
ARIA - Autonomous AI Phone Agent
A complete, self-contained AI agent that understands calls/texts and replies automatically.
Uses FREE cloud APIs and can run 24/7.
"""

from __future__ import annotations

import os
import sys
import json
import time
import sqlite3
import logging
import threading
from datetime import datetime
from pathlib import Path
from contextlib import contextmanager
from typing import Any, Optional
from flask import Flask, request, jsonify, render_template, send_from_directory
from flask_cors import CORS
import requests

logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# ═══════════════════════════════════════════════════════════════
# CONFIGURATION
# ═══════════════════════════════════════════════════════════════

# Free AI APIs (no key required)
FREE_AI_APIS = [
    {
        "name": "Hugging Face Inference API",
        "url": "https://api-inference.huggingface.co/models/microsoft/DialoGPT-medium",
        "headers": {},  # No auth needed for inference
        "method": "post_json",
    },
    {
        "name": "MyMemory Translation API (for understanding)",
        "url": "https://api.mymemory.translated.net/get",
        "method": "get",
    },
]

# Fallback responses when AI is unavailable
FALLBACK_RESPONSES = {
    "greeting": "Hello! I'm ARIA, your personal AI assistant. How can I help you today?",
    "unknown_caller": "I'm sorry, I can't help you right now. Please leave a message.",
    "emergency": "I understand this is urgent. I'm saving your message and will alert the owner immediately.",
    "goodbye": "Thank you for calling. Have a great day!",
    "take_message": "Please leave your message after the tone and I'll make sure the owner gets it.",
    "default": "I understand. Let me save that for you. Is there anything else you need?",
}

# Database setup
DB_PATH = Path("data/aria_agent.db")
DB_PATH.parent.mkdir(exist_ok=True)


@contextmanager
def get_db_connection():
    """Context manager for database connections"""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()


def dict_from_row(row: sqlite3.Row) -> dict:
    """Convert sqlite3.Row to dictionary"""
    return dict(row) if row else {}


# Flask app
app = Flask(__name__, static_folder="static", template_folder="flask_app/templates")
CORS(app)

# Global state
agent_state = {
    "enabled": False,
    "running": False,
    "start_time": None,
    "calls_handled": 0,
    "messages_handled": 0,
    "mode": "standby",
}

# ═══════════════════════════════════════════════════════════════
# DATABASE FUNCTIONS
# ═══════════════════════════════════════════════════════════════


def init_database() -> None:
    """Initialize SQLite database with all tables"""
    with get_db_connection() as conn:
        cursor = conn.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS calls (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                caller_number TEXT NOT NULL,
                caller_name TEXT,
                transcript TEXT,
                ai_response TEXT,
                action_taken TEXT,
                timestamp TEXT NOT NULL,
                duration INTEGER DEFAULT 0,
                blocked INTEGER DEFAULT 0
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                sender_number TEXT NOT NULL,
                sender_name TEXT,
                message_text TEXT NOT NULL,
                ai_response TEXT,
                action_taken TEXT,
                timestamp TEXT NOT NULL,
                blocked INTEGER DEFAULT 0
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS contacts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                phone TEXT NOT NULL UNIQUE,
                category TEXT DEFAULT 'known',
                notes TEXT,
                created_at TEXT NOT NULL
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS activity (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                event_type TEXT NOT NULL,
                message TEXT NOT NULL,
                details TEXT,
                timestamp TEXT NOT NULL
            )
        """)

        defaults = [
            ("agent_name", "ARIA", datetime.now().isoformat()),
            ("user_name", "User", datetime.now().isoformat()),
            ("language", "en-US", datetime.now().isoformat()),
            ("block_unknown", "false", datetime.now().isoformat()),
            ("auto_reply", "true", datetime.now().isoformat()),
        ]

        for key, value, updated_at in defaults:
            cursor.execute(
                """
                INSERT OR IGNORE INTO settings (key, value, updated_at)
                VALUES (?, ?, ?)
            """,
                (key, value, updated_at),
            )

        conn.commit()
    logger.info("Database initialized successfully")


def get_setting(key: str, default: Optional[str] = None) -> Optional[str]:
    """Get a setting from database"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT value FROM settings WHERE key = ?", (key,))
        row = cursor.fetchone()
        return row[0] if row else default


def set_setting(key: str, value: str) -> None:
    """Set a setting in database"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT OR REPLACE INTO settings (key, value, updated_at)
            VALUES (?, ?, ?)
        """,
            (key, value, datetime.now().isoformat()),
        )
        conn.commit()


def log_activity(event_type: str, message: str, details: Optional[dict] = None) -> None:
    """Log an activity to the database"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO activity (event_type, message, details, timestamp)
            VALUES (?, ?, ?, ?)
        """,
            (
                event_type,
                message,
                json.dumps(details or {}),
                datetime.now().isoformat(),
            ),
        )
        conn.commit()
    return row[0] if row else default


def set_setting(key, value):
    """Set a setting in database"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute(
        """
        INSERT OR REPLACE INTO settings (key, value, updated_at)
        VALUES (?, ?, ?)
    """,
        (key, value, datetime.now().isoformat()),
    )
    conn.commit()
    conn.close()


def log_activity(event_type, message, details=None):
    """Log an activity to the database"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute(
        """
        INSERT INTO activity (event_type, message, details, timestamp)
        VALUES (?, ?, ?, ?)
    """,
        (event_type, message, json.dumps(details or {}), datetime.now().isoformat()),
    )
    conn.commit()
    conn.close()


# ═══════════════════════════════════════════════════════════════
# AI ENGINE (FREE CLOUD APIS)
# ═══════════════════════════════════════════════════════════════


class AIAgent:
    """Autonomous AI Agent using free cloud APIs"""

    EMERGENCY_KEYWORDS = frozenset(
        [
            "emergency",
            "help",
            "urgent",
            "911",
            "accident",
            "hospital",
            "police",
            "fire",
            "danger",
            "ambulance",
        ]
    )

    SPAM_KEYWORDS = frozenset(
        [
            "lottery",
            "winner",
            "free money",
            "irs",
            "warrant",
            "discount",
            "click here",
            "prize",
        ]
    )

    POSITIVE_WORDS = frozenset(
        ["good", "great", "thanks", "thank", "happy", "wonderful", "excellent"]
    )

    NEGATIVE_WORDS = frozenset(
        ["bad", "terrible", "awful", "horrible", "worst", "hate", "angry"]
    )

    def __init__(self, max_context: int = 10, max_retries: int = 3):
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": "ARIA/2.0"})
        self.context: list[dict[str, str]] = []
        self.max_context = max_context
        self.max_retries = max_retries

    def understand(self, text: str, context_type: str = "general") -> dict[str, Any]:
        """Understand what the person is saying/texting"""
        text_lower = text.lower().strip()

        is_emergency = bool(self.EMERGENCY_KEYWORDS & set(text_lower.split()))
        is_spam = bool(self.SPAM_KEYWORDS & set(text_lower.split()))

        intent = self._classify_intent(text_lower)
        sentiment = self._analyze_sentiment(text_lower)

        return {
            "is_emergency": is_emergency,
            "is_spam": is_spam,
            "intent": intent,
            "sentiment": sentiment,
            "urgency": "high" if is_emergency else "normal",
        }

    def _classify_intent(self, text_lower: str) -> str:
        """Classify user intent"""
        if any(w in text_lower for w in ["call", "phone", "telephone"]):
            return "call_related"
        if any(w in text_lower for w in ["message", "text", "sms"]):
            return "message_related"
        if any(
            w in text_lower
            for w in ["hello", "hi", "hey", "good morning", "good afternoon"]
        ):
            return "greeting"
        if any(w in text_lower for w in ["bye", "goodbye", "see you", "hang up"]):
            return "goodbye"
        if any(w in text_lower for w in ["name", "who are you", "what are you"]):
            return "identity"
        if any(w in text_lower for w in ["help", "support", "assist"]):
            return "help_request"
        return "general"

    def _analyze_sentiment(self, text_lower: str) -> str:
        """Analyze sentiment"""
        words = set(text_lower.split())
        if self.POSITIVE_WORDS & words:
            return "positive"
        if self.NEGATIVE_WORDS & words:
            return "negative"
        return "neutral"

    def generate_response(
        self,
        user_input: str,
        caller_info: Optional[dict] = None,
        interaction_type: str = "text",
    ) -> dict[str, Any]:
        """Generate an appropriate response using AI or rules"""
        understanding = self.understand(user_input)

        self.context.append({"role": "user", "content": user_input})
        if len(self.context) > self.max_context:
            self.context = self.context[-self.max_context :]

        ai_response = self._try_free_ai(user_input, understanding, interaction_type)

        if ai_response:
            response = ai_response
        else:
            response = self._rule_based_response(
                user_input, understanding, interaction_type
            )

        self.context.append({"role": "assistant", "content": response})

        log_activity(
            "ai_interaction",
            f"Processed {interaction_type}: {user_input[:50]}...",
            {
                "user_input": user_input,
                "ai_response": response,
                "understanding": understanding,
                "interaction_type": interaction_type,
            },
        )

        return {
            "response": response,
            "understanding": understanding,
            "action": self._determine_action(understanding, interaction_type),
        }

    def _try_free_ai(
        self, user_input: str, understanding: dict, interaction_type: str
    ) -> Optional[str]:
        """Try to get AI response from free APIs with retry logic"""
        for attempt in range(self.max_retries):
            try:
                response = self.session.post(
                    "https://api-inference.huggingface.co/models/microsoft/DialoGPT-medium",
                    json={
                        "inputs": f"User: {user_input}\nARIA:",
                        "parameters": {
                            "max_length": 100,
                            "temperature": 0.7,
                            "top_k": 50,
                            "top_p": 0.95,
                        },
                    },
                    timeout=10,
                )

                if response.status_code == 200:
                    result = response.json()
                    if result and len(result) > 0:
                        generated_text = result[0].get("generated_text", "")
                        if "ARIA:" in generated_text:
                            return generated_text.split("ARIA:")[1].strip()

                if attempt < self.max_retries - 1:
                    time.sleep(1)

            except requests.RequestException as e:
                logger.warning(f"AI API attempt {attempt + 1} failed: {e}")
                if attempt < self.max_retries - 1:
                    time.sleep(1)

        return None

    def _rule_based_response(
        self, user_input: str, understanding: dict, interaction_type: str
    ) -> str:
        """Rule-based responses when AI is unavailable"""
        if understanding["is_emergency"]:
            return FALLBACK_RESPONSES["emergency"]

        if understanding["is_spam"]:
            return "This appears to be spam. Goodbye."

        intents = {
            "greeting": FALLBACK_RESPONSES["greeting"],
            "goodbye": FALLBACK_RESPONSES["goodbye"],
            "identity": "I'm ARIA, your personal AI phone assistant. I'm here to help you manage your calls and messages.",
            "help_request": "I'm here to help! Please tell me what you need and I'll assist you or pass along your message.",
        }

        if understanding["intent"] in intents:
            return intents[understanding["intent"]]

        if interaction_type == "call":
            return FALLBACK_RESPONSES["take_message"]

        return FALLBACK_RESPONSES["default"]

    def _determine_action(self, understanding: dict, interaction_type: str) -> str:
        """Determine what action to take based on understanding"""
        if understanding["is_emergency"]:
            return "alert_owner"
        if understanding["is_spam"]:
            return "block"
        if understanding["intent"] == "goodbye":
            return "end_call"
        if interaction_type == "call":
            return "continue_conversation"
        return "save_message"


# Global AI agent instance
ai_agent = AIAgent()

# ═══════════════════════════════════════════════════════════════
# FLASK ROUTES
# ═══════════════════════════════════════════════════════════════


@app.route("/")
def index():
    """Serve the main dashboard"""
    return render_template("index.html")


@app.route("/iphone")
def iphone():
    """Serve the iPhone mobile view"""
    return render_template("iphone.html")


@app.route("/health")
def health():
    """Health check endpoint"""
    return jsonify(
        {
            "status": "healthy",
            "agent_enabled": agent_state["enabled"],
            "running": agent_state["running"],
            "uptime": str(datetime.now() - agent_state["start_time"])
            if agent_state["start_time"]
            else None,
            "calls_handled": agent_state["calls_handled"],
            "messages_handled": agent_state["messages_handled"],
        }
    )


@app.route("/api/status")
def api_status():
    """Get current agent status"""
    return jsonify(
        {
            "enabled": agent_state["enabled"],
            "running": agent_state["running"],
            "mode": agent_state["mode"],
            "uptime": str(datetime.now() - agent_state["start_time"])
            if agent_state["start_time"]
            else None,
            "stats": {
                "calls_handled": agent_state["calls_handled"],
                "messages_handled": agent_state["messages_handled"],
            },
        }
    )


@app.route("/api/toggle", methods=["POST"])
def toggle_agent():
    """Turn the AI agent on or off"""
    data = request.get_json()
    agent_state["enabled"] = data.get("enabled", False)

    if agent_state["enabled"] and not agent_state["running"]:
        agent_state["running"] = True
        agent_state["start_time"] = datetime.now()
        agent_state["mode"] = "active"
        log_activity("agent_control", "Agent turned ON")
        logger.info("ARIA Agent is now ACTIVE and listening...")

    elif not agent_state["enabled"]:
        agent_state["running"] = False
        agent_state["mode"] = "standby"
        log_activity("agent_control", "Agent turned OFF")
        logger.info("ARIA Agent is now STANDBY")

    set_setting("agent_enabled", str(agent_state["enabled"]))

    return jsonify(
        {
            "success": True,
            "enabled": agent_state["enabled"],
            "running": agent_state["running"],
        }
    )


@app.route("/api/chat", methods=["POST"])
def api_chat():
    """Process a chat message or command"""
    if not agent_state["enabled"]:
        return jsonify(
            {
                "error": "Agent is not enabled",
                "response": "I'm currently offline. Please enable me first.",
            }
        ), 403

    data = request.get_json()
    message = data.get("message", "").strip()

    if not message:
        return jsonify({"error": "No message provided"}), 400

    # Process with AI
    result = ai_agent.generate_response(message, interaction_type="command")

    return jsonify(
        {
            "success": True,
            "response": result["response"],
            "understanding": result["understanding"],
            "action": result["action"],
        }
    )


@app.route("/api/call/simulate", methods=["POST"])
def simulate_call():
    """Simulate an incoming call (for testing)"""
    if not agent_state["enabled"]:
        return jsonify({"error": "Agent is not enabled"}), 403

    data = request.get_json()
    caller_number = data.get("number", "Unknown")
    caller_message = data.get("message", "Hello")

    result = ai_agent.generate_response(
        caller_message, caller_info={"number": caller_number}, interaction_type="call"
    )

    agent_state["calls_handled"] += 1

    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO calls (caller_number, transcript, ai_response, action_taken, timestamp)
            VALUES (?, ?, ?, ?, ?)
        """,
            (
                caller_number,
                caller_message,
                result["response"],
                result["action"],
                datetime.now().isoformat(),
            ),
        )
        conn.commit()

    log_activity(
        "call_handled",
        f"Simulated call from {caller_number}",
        {"message": caller_message, "response": result["response"]},
    )

    return jsonify(
        {
            "success": True,
            "caller_number": caller_number,
            "ai_response": result["response"],
            "understanding": result["understanding"],
            "action": result["action"],
        }
    )


@app.route("/api/message/simulate", methods=["POST"])
def simulate_message():
    """Simulate an incoming message (for testing)"""
    if not agent_state["enabled"]:
        return jsonify({"error": "Agent is not enabled"}), 403

    data = request.get_json()
    sender_number = data.get("number", "Unknown")
    message_text = data.get("message", "Hello")

    result = ai_agent.generate_response(
        message_text, caller_info={"number": sender_number}, interaction_type="sms"
    )

    agent_state["messages_handled"] += 1

    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO messages (sender_number, message_text, ai_response, action_taken, timestamp)
            VALUES (?, ?, ?, ?, ?)
        """,
            (
                sender_number,
                message_text,
                result["response"],
                result["action"],
                datetime.now().isoformat(),
            ),
        )
        conn.commit()

    log_activity(
        "message_handled",
        f"Simulated message from {sender_number}",
        {"message": message_text, "response": result["response"]},
    )

    return jsonify(
        {
            "success": True,
            "sender_number": sender_number,
            "ai_response": result["response"],
            "understanding": result["understanding"],
            "action": result["action"],
        }
    )


@app.route("/api/contacts", methods=["GET", "POST"])
def api_contacts():
    """Manage contacts"""
    with get_db_connection() as conn:
        cursor = conn.cursor()

        if request.method == "GET":
            cursor.execute("SELECT * FROM contacts ORDER BY name")
            contacts = [dict_from_row(row) for row in cursor.fetchall()]
            return jsonify(contacts)

        data = request.get_json()
        name = data.get("name", "").strip()
        phone = data.get("phone", "").strip()
        category = data.get("category", "known").strip()

        if not name or not phone:
            return jsonify({"error": "Name and phone required"}), 400

        cursor.execute(
            """
            INSERT OR REPLACE INTO contacts (name, phone, category, created_at)
            VALUES (?, ?, ?, ?)
        """,
            (name, phone, category, datetime.now().isoformat()),
        )
        conn.commit()

    log_activity("contact_added", f"Added contact: {name}")

    return jsonify({"success": True})


@app.route("/api/activity", methods=["GET"])
def api_activity():
    """Get recent activity log"""
    limit = request.args.get("limit", 50)
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT * FROM activity ORDER BY timestamp DESC LIMIT ?", (int(limit),)
        )
        activities = [dict_from_row(row) for row in cursor.fetchall()]
    return jsonify(activities)


@app.route("/api/calls", methods=["GET"])
def api_calls():
    """Get recent calls"""
    limit = request.args.get("limit", 50)
    with get_db_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT * FROM calls ORDER BY timestamp DESC LIMIT ?", (int(limit),)
        )
        calls = [dict_from_row(row) for row in cursor.fetchall()]
    return jsonify(calls)


@app.route("/api/messages", methods=["GET"])
def api_messages():
    """Get recent messages"""
    limit = request.args.get("limit", 50)
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute(
        "SELECT * FROM messages ORDER BY timestamp DESC LIMIT ?", (int(limit),)
    )
    messages = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return jsonify(messages)


# ═══════════════════════════════════════════════════════════════
# AUTO-START AND 24/7 FUNCTIONALITY
# ═══════════════════════════════════════════════════════════════


def auto_recovery():
    """Auto-recovery mechanism to keep agent running 24/7"""
    while True:
        try:
            time.sleep(60)  # Check every minute

            if agent_state["enabled"] and not agent_state["running"]:
                print("⚠️ Agent stopped unexpectedly. Restarting...")
                agent_state["running"] = True
                agent_state["start_time"] = datetime.now()
                log_activity("auto_recovery", "Agent auto-recovered")

        except Exception as e:
            print(f"Auto-recovery error: {e}")


def print_banner():
    """Print startup banner"""
    print("""
╔═══════════════════════════════════════════════════════════════╗
║                                                               ║
║   █████╗ ██████╗ ██╗   ██╗ █████╗ ███╗   ██╗ ██████╗███████╗  ║
║  ██╔══██╗██╔══██╗██║   ██║██╔══██╗████╗  ██║██╔════╝██╔════╝  ║
║  ███████║██║  ██║██║   ██║███████║██╔██╗ ██║██║     ███████╗  ║
║  ██╔══██║██║  ██║╚██╗ ██╔╝██╔══██║██║╚██╗██║██║     ╚════██║  ║
║  ██║  ██║██████╔╝ ╚████╔╝ ██║  ██║██║ ╚████║╚██████╗███████║  ║
║  ╚═╝  ╚═╝╚═════╝   ╚═══╝  ╚═╝  ╚═╝╚═╝  ╚═══╝ ╚═════╝╚══════╝  ║
║                                                               ║
║            Autonomous AI Phone Agent v2.0                     ║
║                                                               ║
╚═══════════════════════════════════════════════════════════════╝
    """)
    print("🚀 ARIA Agent Starting...")
    print(f"📊 Dashboard: http://localhost:5000")
    print(f"📱 iPhone View: http://localhost:5000/iphone")
    print(f"🔧 Health Check: http://localhost:5000/health")
    print(f"📡 API Status: http://localhost:5000/api/status")
    print()


# ═══════════════════════════════════════════════════════════════
# MAIN ENTRY POINT
# ═══════════════════════════════════════════════════════════════

if __name__ == "__main__":
    print_banner()

    # Initialize database
    init_database()

    # Load saved state
    saved_enabled = get_setting("agent_enabled", "false") == "true"
    if saved_enabled:
        agent_state["enabled"] = True
        agent_state["running"] = True
        agent_state["start_time"] = datetime.now()
        agent_state["mode"] = "active"
        print("✅ Agent restored to ACTIVE state")

    # Start auto-recovery thread
    recovery_thread = threading.Thread(target=auto_recovery, daemon=True)
    recovery_thread.start()

    print("✅ ARIA Agent is ready!")
    print("🌐 Starting web server on port 5000...")
    print()

    # Run Flask app
    app.run(host="0.0.0.0", port=5000, debug=False, threaded=True)
