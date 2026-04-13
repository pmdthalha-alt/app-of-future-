#!/usr/bin/env python3
"""
================================================================================
✅ ARIA CUSTOM FREE AI API - 100% OFFLINE, 100% FREE
✅ NO PAID SERVICES - NO EXTERNAL APIS - NO INTERNET REQUIRED
✅ YOUR OWN PERSONAL AI ASSISTANT
================================================================================
A complete, intelligent local AI that:
- Remembers conversations
- Understands context
- Generates smart responses
- Optionally uses Ollama/LM Studio if available
- Falls back to intelligent rules when no local model
================================================================================
"""

from flask import Flask, request, jsonify
from flask_cors import CORS
import json
import re
import os
import sqlite3
import tempfile
from datetime import datetime
from pathlib import Path
from collections import deque

app = Flask(__name__)
CORS(app)

BASE_DIR = Path(__file__).resolve().parent
if os.getenv("VERCEL") == "1":
    DATA_DIR = Path(tempfile.gettempdir()) / "aria_data"
else:
    DATA_DIR = BASE_DIR / "data"
MEMORY_DB = DATA_DIR / "ai_memory.db"

DATA_DIR.mkdir(parents=True, exist_ok=True)

CONVERSATION_MEMORY = {}
MAX_MEMORY_PER_CONTACT = 10

EMERGENCY_KEYWORDS = [
    "emergency",
    "help",
    "urgent",
    "hospital",
    "police",
    "fire",
    "danger",
    "911",
    "accident",
    "hurt",
    "dying",
    "bleeding",
    "unconscious",
    "choking",
    "overdose",
    "suicide",
    "assault",
    "robbery",
    "break-in",
    "heart attack",
    "stroke",
    "seizure",
    "allergic",
    "reaction",
]

SPAM_KEYWORDS = [
    "win",
    "free",
    "click",
    "lottery",
    "winner",
    "discount",
    "irs",
    "warrant",
    "verify",
    "account",
    "suspended",
    "limited",
    "verify your",
    "click here",
    "congratulations",
    "you won",
    "claim now",
    "act now",
    "bonus",
    "prize",
    "congrats",
    "selected",
    "lucky",
    "winner",
    "gift card",
    "bitcoin",
    "crypto",
    "investment opportunity",
    "make money fast",
    "work from home",
    "mlm",
]

SALES_KEYWORDS = [
    "sales",
    "buy",
    "purchase",
    "order",
    "deal",
    "offer",
    "discount",
    "price",
    "quote",
    "product",
    "service",
    "upgrade",
    "subscribe",
    "renew",
    "cancel",
    "contract",
    "billing",
    "invoice",
    "payment",
    "refund",
    "guarantee",
    "warranty",
]

APPOINTMENT_KEYWORDS = [
    "appointment",
    "schedule",
    "book",
    "meeting",
    "reserve",
    "time",
    "date",
    "available",
    "hours",
    "open",
    "close",
    "tomorrow",
    "today",
    "week",
    "monday",
    "tuesday",
    "wednesday",
    "thursday",
    "friday",
    "saturday",
    "sunday",
]

INTENT_PATTERNS = {
    "emergency": {
        "patterns": [
            r"\b(?:emergency|urgent|help|hospital|police|fire|911|danger)\b",
            r"\b(?:need|want|have to).{0,20}(?:help|doctor|hospital|police)\b",
        ],
        "priority": 100,
    },
    "spam": {
        "patterns": [
            r"\b(?:win|free|click|lottery|winner|congratulations|you won)\b",
            r"(?:click here|act now|immediately)",
        ],
        "priority": 90,
    },
    "appointment": {
        "patterns": [
            r"\b(?:appointment|schedule|book|reserve|meeting)\b",
            r"\b(?:available|available|open)\b.*\b(?:time|date)\b",
        ],
        "priority": 70,
    },
    "callback": {
        "patterns": [
            r"\b(?:call back|return call|please call|please contact)\b",
            r"\bwant.*call.*back\b",
        ],
        "priority": 60,
    },
    "sales": {
        "patterns": [
            r"\b(?:sales|buy|purchase|order|quote|price|discount|deal)\b",
            r"\b(?:interested|let me know)\b.*\b(?:product|service)\b",
        ],
        "priority": 50,
    },
    "question": {
        "patterns": [
            r"\?(?:\s|$)",
            r"\b(?:who|what|when|where|why|how|can|do|does|is|are|will|would|could|should)\b",
        ],
        "priority": 40,
    },
    "message": {
        "patterns": [
            r"\b(?:leave|give|tell|pass).{0,15}(?:message|note|information)\b",
            r"\b(?:please|just).{0,15}(?:tell|let)\b.*\b(?:know|contact)\b",
        ],
        "priority": 30,
    },
    "info": {
        "patterns": [
            r"\b(?:information|details|details about|more info)\b",
            r"\b(?:tell|explain|describe|describe)\b.*\b(?:about|more)\b",
        ],
        "priority": 20,
    },
    "general": {"patterns": [r".*"], "priority": 10},
}

GREETING_RESPONSES = [
    "Hello! How can I help you today?",
    "Hi there! What can I do for you?",
    "Hey! Thanks for reaching out. How may I assist you?",
    "Good {time}! I'm here to help. What do you need?",
]

QUESTION_RESPONSES = [
    "That's a great question. Let me make sure {owner} gets your question.",
    "I'll pass that along to {owner}. Is there anything else?",
    "Thanks for asking. I'll make sure {owner} sees this.",
    "I'll relay your question to {owner}. Would you like to leave a message?",
]

MESSAGE_TAKEN_RESPONSES = [
    "I've saved your message. {owner} will get back to you soon.",
    "Your message has been noted. {owner} will contact you shortly.",
    "I've recorded your message. Expect a callback from {owner}.",
    "Done! Your message has been saved for {owner}.",
]

GOODBYE_RESPONSES = [
    "Thank you! Have a great day!",
    "Goodbye! Talk to you soon!",
    "Thanks for calling! Take care!",
    "You're welcome! Goodbye!",
]


def get_time_greeting():
    hour = datetime.now().hour
    if hour < 12:
        return "morning"
    elif hour < 17:
        return "afternoon"
    else:
        return "evening"


def init_memory_db():
    conn = sqlite3.connect(MEMORY_DB)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS conversations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            contact_phone TEXT NOT NULL,
            role TEXT NOT NULL,
            content TEXT NOT NULL,
            intent TEXT,
            created_at TEXT NOT NULL
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS contacts_cache (
            phone TEXT PRIMARY KEY,
            name TEXT,
            notes TEXT,
            last_seen TEXT
        )
    """)
    conn.commit()
    conn.close()


def save_conversation(phone, role, content, intent="general"):
    conn = sqlite3.connect(MEMORY_DB)
    conn.execute(
        "INSERT INTO conversations (contact_phone, role, content, intent, created_at) VALUES (?, ?, ?, ?, ?)",
        (phone, role, content, intent, datetime.now().isoformat()),
    )
    conn.commit()
    conn.close()


def get_conversation_history(phone, limit=10):
    conn = sqlite3.connect(MEMORY_DB)
    cursor = conn.execute(
        "SELECT role, content, intent, created_at FROM conversations WHERE contact_phone = ? ORDER BY created_at DESC LIMIT ?",
        (phone, limit),
    )
    rows = cursor.fetchall()
    conn.close()
    return [
        {"role": r[0], "content": r[1], "intent": r[2], "at": r[3]}
        for r in reversed(rows)
    ]


def cache_contact(phone, name="", notes=""):
    conn = sqlite3.connect(MEMORY_DB)
    conn.execute(
        "INSERT OR REPLACE INTO contacts_cache (phone, name, notes, last_seen) VALUES (?, ?, ?, ?)",
        (phone, name, notes, datetime.now().isoformat()),
    )
    conn.commit()
    conn.close()


def lookup_contact(phone):
    conn = sqlite3.connect(MEMORY_DB)
    cursor = conn.execute(
        "SELECT name, notes FROM contacts_cache WHERE phone = ?", (phone,)
    )
    row = cursor.fetchone()
    conn.close()
    return {"name": row[0], "notes": row[1]} if row else None


def detect_emergency(text):
    text_lower = text.lower()
    score = sum(1 for kw in EMERGENCY_KEYWORDS if kw in text_lower)
    return score >= 1


def detect_spam(text):
    text_lower = text.lower()
    score = sum(1 for kw in SPAM_KEYWORDS if kw in text_lower)
    return score >= 2 or any(
        p in text_lower for p in ["click here", "act now", "you won", "congratulations"]
    )


def detect_intent(message):
    message_lower = message.lower()
    scores = {}

    for intent_name, intent_data in INTENT_PATTERNS.items():
        score = 0
        for pattern in intent_data["patterns"]:
            if re.search(pattern, message_lower, re.IGNORECASE):
                score = intent_data["priority"]
        if score > 0:
            scores[intent_name] = score

    if not scores:
        return "general"

    return max(scores, key=scores.get)


def extract_entities(message):
    entities = {
        "name": None,
        "phone": None,
        "time": None,
        "date": None,
        "appointment": None,
        "company": None,
        "product": None,
        "price": None,
    }

    name_patterns = [
        r"my name is (\w+)",
        r"i am (\w+)",
        r"this is (\w+)",
        r"(\w+) calling",
    ]
    for pattern in name_patterns:
        match = re.search(pattern, message, re.IGNORECASE)
        if match:
            entities["name"] = match.group(1).title()
            break

    phone_pattern = r"(\+?[\d\s\-()]{10,})"
    match = re.search(phone_pattern, message)
    if match:
        entities["phone"] = re.sub(r"[^\d+]", "", match.group(1))

    date_patterns = [
        r"\b(monday|tuesday|wednesday|thursday|friday|saturday|sunday)\b",
        r"\b(tomorrow|today|next week)\b",
        r"\b(\d{1,2})[/\-](\d{1,2})\b",
    ]
    for pattern in date_patterns:
        match = re.search(pattern, message, re.IGNORECASE)
        if match:
            entities["date"] = match.group(0)
            break

    time_pattern = r"\b(\d{1,2}):(\d{2})\b"
    match = re.search(time_pattern, message)
    if match:
        entities["time"] = f"{match.group(1)}:{match.group(2)}"

    company_patterns = [
        r"(?:from|at|with) (\w+(?:\s+\w+)?)",
        r"(\w+)\s+(?:company|corp|business)",
    ]
    for pattern in company_patterns:
        match = re.search(pattern, message, re.IGNORECASE)
        if match and len(match.group(1)) > 2:
            entities["company"] = match.group(1)
            break

    price_pattern = r"\$?(\d+(?:,\d{3})*(?:\.\d{2})?)"
    match = re.search(price_pattern, message)
    if match:
        entities["price"] = match.group(1)

    return entities


def is_greeting(message):
    greetings = [
        "hello",
        "hi",
        "hey",
        "good morning",
        "good afternoon",
        "good evening",
        "howdy",
        "hey there",
    ]
    return any(g in message.lower() for g in greetings)


def is_goodbye(message):
    goodbyes = [
        "bye",
        "goodbye",
        "see you",
        "talk later",
        "later",
        "thanks",
        "thank you",
        "that's all",
    ]
    return any(g in message.lower() for g in goodbyes)


def is_affirmative(message):
    affirmatives = [
        "yes",
        "yeah",
        "yep",
        "sure",
        "ok",
        "okay",
        "correct",
        "right",
        "exactly",
        "please do",
    ]
    return any(a in message.lower() for a in affirmatives)


def is_negative(message):
    negatives = ["no", "nope", "nah", "not", "don't", "cant", "can't", "won't", "never"]
    return any(n in message.lower() for n in negatives)


def is_question(message):
    question_indicators = [
        "?",
        "who ",
        "what ",
        "when ",
        "where ",
        "why ",
        "how ",
        "can ",
        "do ",
        "does ",
        "is ",
        "are ",
        "will ",
        "would ",
        "could ",
        "should ",
    ]
    return any(
        q in message.lower() for q in question_indicators
    ) or message.strip().endswith("?")


def generate_response(
    message, intent, entities, contact_name, user_name, agent_name, interaction_type
):
    message_lower = message.lower()

    if is_greeting(message):
        time_greeting = get_time_greeting()
        response = random_choice(GREETING_RESPONSES).format(time=time_greeting)
        if contact_name:
            response = f"Hello {contact_name}! {response}"
        return response

    if is_goodbye(message):
        return random_choice(GOODBYE_RESPONSES)

    if intent == "emergency":
        return "I've marked this as urgent and will alert the owner immediately. Please stay on the line if this is a real emergency."

    if intent == "spam":
        return ""

    if intent == "question":
        template = random_choice(QUESTION_RESPONSES)
        return template.format(owner=user_name)

    if intent == "message" or intent == "callback":
        template = random_choice(MESSAGE_TAKEN_RESPONSES)
        return template.format(owner=user_name)

    if intent == "appointment":
        return f"I've noted your request for an appointment. {user_name} will contact you to confirm a time."

    if intent == "sales":
        return f"Thank you for your interest. I'll make sure {user_name} knows you're interested in what you're offering. Would you like to leave your contact information?"

    if interaction_type == "call":
        return "Please tell me briefly what you need and I'll save it for the owner."

    return "I've saved your message. I'll make sure the owner gets it."


def random_choice(options):
    import random

    return options[random.randint(0, len(options) - 1)]


def process_ai_request(
    message,
    interaction_type="command",
    known_contact=False,
    contact_name="",
    user_name="Mohammed",
    agent_name="ARIA",
    phone_number="",
):
    """
    ================================================================================
    MAIN AI PROCESSOR - 100% FREE, 100% OFFLINE
    ================================================================================
    """

    if not message or not message.strip():
        return {
            "reply": "Hello! How can I help you today?",
            "action": "continue",
            "summary": "Greeting",
            "classification": "normal",
            "is_emergency": False,
            "is_spam": False,
            "caller_intent": "greeting",
            "should_block": False,
            "provider": "custom_free_ai",
            "mode": "offline",
            "free": True,
            "entities": {},
            "conversation_id": None,
        }

    message = message.strip()
    phone = phone_number or "unknown"

    if known_contact and contact_name:
        cache_contact(phone, contact_name)

    is_emergency = detect_emergency(message)
    is_spam = detect_spam(message)
    intent = detect_intent(message)
    entities = extract_entities(message)

    save_conversation(phone, "user", message, intent)

    action = "continue"
    classification = "normal"
    reply = ""

    if is_spam:
        action = "block"
        classification = "spam"
        reply = ""
        should_block = True
    elif is_emergency:
        action = "take_message"
        classification = "urgent"
        reply = "I've marked this as urgent and saved it for immediate review."
        should_block = False
    else:
        reply = generate_response(
            message,
            intent,
            entities,
            contact_name,
            user_name,
            agent_name,
            interaction_type,
        )

        if intent in ["message", "callback", "appointment"]:
            action = "take_message"
        elif intent == "question":
            action = "continue"
        elif is_goodbye(message):
            action = "end"
        else:
            action = "take_message"

        should_block = False

    if classification == "normal" and intent != "general":
        classification = intent

    history = get_conversation_history(phone)

    conversation_id = f"conv_{phone}_{datetime.now().timestamp()}"

    return {
        "reply": reply,
        "action": action,
        "summary": message[:120] if len(message) > 120 else message,
        "classification": classification,
        "is_emergency": is_emergency,
        "is_spam": is_spam,
        "caller_intent": intent,
        "should_block": should_block,
        "provider": "custom_free_ai",
        "mode": "offline",
        "free": True,
        "entities": entities,
        "conversation_id": conversation_id,
        "history_count": len(history),
        "offline": True,
    }


def check_local_models():
    """Check if Ollama or LM Studio is available"""
    models = {"ollama": False, "lm_studio": False, "available": []}

    try:
        import requests

        r = requests.get("http://localhost:11434/api/tags", timeout=2)
        if r.status_code == 200:
            models["ollama"] = True
            models["available"].append("ollama")
    except:
        pass

    try:
        import requests

        r = requests.get("http://localhost:1234/v1/models", timeout=2)
        if r.status_code == 200:
            models["lm_studio"] = True
            models["available"].append("lm_studio")
    except:
        pass

    return models


@app.route("/api/ai/chat", methods=["POST"])
def ai_chat():
    """Custom Free AI Chat Endpoint"""
    data = request.get_json(silent=True) or {}
    result = process_ai_request(
        message=data.get("message", ""),
        interaction_type=data.get("type", "command"),
        known_contact=data.get("known_contact", False),
        contact_name=data.get("contact_name", ""),
        user_name=data.get("user_name", "Mohammed"),
        agent_name=data.get("agent_name", "ARIA"),
        phone_number=data.get("phone", ""),
    )
    return jsonify(result)


@app.route("/api/ai/chatWithModel", methods=["POST"])
def ai_chat_with_model():
    """Chat using local model (Ollama/LM Studio) if available, otherwise fallback"""
    data = request.get_json(silent=True) or {}
    message = data.get("message", "")
    phone = data.get("phone", "unknown")
    interaction_type = data.get("type", "command")

    local_models = check_local_models()

    if local_models["available"]:
        model = local_models["available"][0]

        try:
            import requests

            history = get_conversation_history(phone, limit=5)

            messages = []
            for msg in history:
                role = "user" if msg["role"] == "user" else "assistant"
                messages.append({"role": role, "content": msg["content"]})
            messages.append({"role": "user", "content": message})

            system_prompt = f"""You are {data.get("agent_name", "ARIA")}, a helpful AI assistant for {data.get("user_name", "Mohammed")}. 
You answer calls and texts professionally. Keep responses brief (1-2 sentences).
Classify the caller's intent and determine appropriate action.
Return a JSON with: reply, action (continue/take_message/end/block), summary, classification, is_emergency, is_spam, caller_intent, should_block."""

            if model == "ollama":
                r = requests.post(
                    "http://localhost:11434/api/chat",
                    json={
                        "model": "llama3",
                        "messages": [{"role": "system", "content": system_prompt}]
                        + messages,
                        "stream": False,
                    },
                    timeout=30,
                )
                if r.status_code == 200:
                    response = r.json()["message"]["content"]
                    try:
                        result = json.loads(response)
                        result["provider"] = "ollama"
                        result["mode"] = "local_model"
                        return jsonify(result)
                    except:
                        pass
            elif model == "lm_studio":
                r = requests.post(
                    "http://localhost:1234/v1/chat/completions",
                    json={
                        "model": "local-model",
                        "messages": [{"role": "system", "content": system_prompt}]
                        + messages,
                    },
                    timeout=30,
                )
                if r.status_code == 200:
                    response = r.json()["choices"][0]["message"]["content"]
                    try:
                        result = json.loads(response)
                        result["provider"] = "lm_studio"
                        result["mode"] = "local_model"
                        return jsonify(result)
                    except:
                        pass
        except Exception as e:
            pass

    result = process_ai_request(
        message=message,
        interaction_type=interaction_type,
        known_contact=data.get("known_contact", False),
        contact_name=data.get("contact_name", ""),
        user_name=data.get("user_name", "Mohammed"),
        agent_name=data.get("agent_name", "ARIA"),
        phone_number=phone,
    )
    return jsonify(result)


@app.route("/api/ai/status")
def ai_status():
    """AI Status Endpoint"""
    local_models = check_local_models()
    return jsonify(
        {
            "status": "running",
            "type": "CUSTOM_FREE_AI",
            "mode": "offline",
            "cost": "$0.00 FOREVER",
            "no_payment_required": True,
            "no_api_keys": True,
            "completely_free": True,
            "local_models": local_models,
            "features": [
                "conversation_memory",
                "intent_detection",
                "entity_extraction",
                "smart_responses",
                "emergency_detection",
                "spam_filtering",
                "optional_llama_support",
            ],
        }
    )


@app.route("/api/ai/history/<phone>")
def get_history(phone):
    """Get conversation history for a contact"""
    history = get_conversation_history(phone)
    return jsonify({"phone": phone, "history": history, "count": len(history)})


@app.route("/api/ai/history/<phone>", methods=["DELETE"])
def clear_history(phone):
    """Clear conversation history"""
    conn = sqlite3.connect(MEMORY_DB)
    conn.execute("DELETE FROM conversations WHERE contact_phone = ?", (phone,))
    conn.commit()
    conn.close()
    return jsonify({"success": True, "message": f"History cleared for {phone}"})


@app.route("/api/ai/models")
def list_models():
    """List available local models"""
    local_models = check_local_models()
    return jsonify(local_models)


@app.route("/health")
def health():
    return jsonify(
        {
            "status": "ok",
            "service": "custom_free_ai",
            "time": datetime.now().isoformat(),
        }
    )


init_memory_db()

if __name__ == "__main__":
    print("=" * 70)
    print("✅ ARIA CUSTOM FREE AI API - RUNNING")
    print("=" * 70)
    print("✅ 100% FREE - NO COSTS EVER")
    print("✅ NO PAID SERVICES - NO EXTERNAL APIS")
    print("✅ Works completely offline on your computer")
    print("✅ Optional Ollama/LM Studio support if available")
    print("")
    print("📡 Available Endpoints:")
    print("   POST /api/ai/chat          - Basic AI chat")
    print("   POST /api/ai/chatWithModel   - Chat with local model if available")
    print("   GET  /api/ai/status        - AI status & info")
    print("   GET  /api/ai/history/<phone> - Get conversation history")
    print("   GET  /api/ai/models       - List available local models")
    print("")
    print("🌐 Port: 5001")
    print("=" * 70)

    local_models = check_local_models()
    if local_models["available"]:
        print(f"🤖 Local models available: {', '.join(local_models['available'])}")
    else:
        print("💡 Tip: Install Ollama for smarter AI responses!")
        print("   Download: https://ollama.com")

    app.run(port=5001, debug=False, host="0.0.0.0")
