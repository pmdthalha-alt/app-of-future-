#!/usr/bin/env python3
"""
✅ 100% FREE OFFLINE LOCAL AI API
✅ NO PAID SERVICES
✅ NO EXTERNAL APIS
✅ RUNS COMPLETELY ON YOUR COMPUTER
✅ ZERO COSTS FOREVER
"""

from flask import Flask, request, jsonify
from flask_cors import CORS
import json
import re

app = Flask(__name__)
CORS(app)

EMERGENCY_KEYWORDS = ["emergency", "help", "urgent", "hospital", "police", "fire", "danger", "911", "accident", "hurt"]
SPAM_KEYWORDS = ["win", "free", "click", "lottery", "winner", "discount", "irs", "warrant", "verify", "account"]

def process_ai_request(message, interaction_type="command", known_contact=False, contact_name="", user_name="Mohammed", agent_name="ARIA"):
    """
    100% FREE LOCAL AI PROCESSOR
    No external calls, no internet required
    Works completely offline
    """
    
    message_lower = message.lower()
    
    # Detect patterns
    is_emergency = any(kw in message_lower for kw in EMERGENCY_KEYWORDS)
    is_spam = any(kw in message_lower for kw in SPAM_KEYWORDS)
    is_question = "?" in message or message_lower.startswith(("who", "what", "when", "where", "why", "how", "can", "is", "are", "do"))
    
    # Determine action
    action = "end"
    reply = ""
    
    if is_spam:
        action = "block"
        reply = ""
        classification = "spam"
    elif is_emergency:
        action = "take_message"
        reply = "This has been marked urgent and saved for immediate review."
        classification = "urgent"
    elif is_question:
        action = "continue"
        reply = "I will pass your question to Mohammed."
        classification = "normal"
    elif interaction_type == "call":
        action = "take_message"
        reply = "Please leave your message and I will save it."
        classification = "normal"
    else:
        action = "end"
        reply = "Thank you. Your message has been saved."
        classification = "normal"
    
    if known_contact and contact_name:
        reply = f"Hello {contact_name}. {reply}"
    
    return {
        "reply": reply,
        "action": action,
        "summary": message[:120],
        "classification": classification,
        "is_emergency": is_emergency,
        "is_spam": is_spam,
        "caller_intent": detect_intent(message),
        "should_block": is_spam,
        "provider": "free_local_ai",
        "offline": True,
        "free": True
    }

def detect_intent(message):
    msg = message.lower()
    if any(k in msg for k in EMERGENCY_KEYWORDS): return "emergency"
    if any(k in msg for k in SPAM_KEYWORDS): return "spam"
    if "appointment" in msg: return "appointment"
    if "call back" in msg or "return call" in msg: return "call_back_request"
    if "message" in msg or "tell" in msg: return "leave_message"
    if "question" in msg or "?" in msg: return "question"
    if "sales" in msg or "sell" in msg: return "sales_call"
    return "general_inquiry"

@app.route("/api/ai/chat", methods=["POST"])
def ai_chat():
    """Free AI API endpoint"""
    data = request.get_json(silent=True) or {}
    result = process_ai_request(
        message = data.get("message", ""),
        interaction_type = data.get("type", "command"),
        known_contact = data.get("known_contact", False),
        contact_name = data.get("contact_name", ""),
        user_name = data.get("user_name", "Mohammed"),
        agent_name = data.get("agent_name", "ARIA")
    )
    return jsonify(result)

@app.route("/api/ai/status")
def ai_status():
    return jsonify({
        "status": "running",
        "type": "FREE_LOCAL_AI",
        "offline": True,
        "cost": "$0.00 FOREVER",
        "no_payment_required": True,
        "no_api_keys": True,
        "completely_free": True
    })

if __name__ == "__main__":
    print("=" * 60)
    print("✅ FREE LOCAL AI API RUNNING")
    print("✅ 100% FREE - NO COSTS EVER")
    print("✅ NO PAID SERVICES - NO EXTERNAL APIS")
    print("✅ Runs completely offline on your computer")
    print("✅ Port: 5001")
    print("=" * 60)
    app.run(port=5001, debug=False)