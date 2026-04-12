import os
import json
from datetime import datetime
from functools import wraps
from typing import Optional, Any
from flask import Flask, request, jsonify, Response, render_template, send_file
from flask_cors import CORS
from flask_sqlalchemy import SQLAlchemy
from twilio.twiml.voice_response import (
    VoiceResponse,
    Gather,
    Say,
    Play,
    Record,
    Redirect,
)
from twilio.twiml.messaging_response import MessagingResponse
from twilio.rest import Client
import requests
from dotenv import load_dotenv
import logging
from pathlib import Path
import io
import base64

load_dotenv()

logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

app = Flask(__name__)
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///aria.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
CORS(app)
db = SQLAlchemy(app)

# Config - Use LM Studio (free local AI)
LM_STUDIO_URL = os.getenv("LM_STUDIO_URL", "http://localhost:1234/v1/chat/completions")
LM_STUDIO_MODEL = os.getenv("LM_STUDIO_MODEL", "qwen2.5")
OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3")

openai_api_key = os.getenv("OPENAI_API_KEY", "")
ELEVENLABS_API_KEY = os.getenv("ELEVENLABS_API_KEY")
ELEVENLABS_VOICE_ID = os.getenv("ELEVENLABS_VOICE_ID", "Rachel")
TWILIO_ACCOUNT_SID = os.getenv("TWILIO_ACCOUNT_SID")
TWILIO_AUTH_TOKEN = os.getenv("TWILIO_AUTH_TOKEN")
TWILIO_PHONE_NUMBER = os.getenv("TWILIO_PHONE_NUMBER")
USER_PHONE = os.getenv("USER_PHONE")

# Initialize ElevenLabs if available
elevenlabs_client = None
if ELEVENLABS_API_KEY:
    try:
        from elevenlabs import generate, play, set_api_key

        set_api_key(ELEVENLABS_API_KEY)
        elevenlabs_client = True
        logger.info("ElevenLabs initialized successfully")
    except Exception as e:
        logger.warning(f"ElevenLabs not available: {e}")


def require_twilio(f):
    """Decorator to check Twilio configuration"""

    @wraps(f)
    def decorated(*args, **kwargs):
        if not TWILIO_ACCOUNT_SID or not TWILIO_AUTH_TOKEN:
            return jsonify({"error": "Twilio not configured"}), 500
        return f(*args, **kwargs)

    return decorated


# Database Models
class Call(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    caller = db.Column(db.String(50))
    caller_name = db.Column(db.String(100))
    call_sid = db.Column(db.String(100), unique=True)
    start_time = db.Column(db.DateTime, default=datetime.utcnow)
    end_time = db.Column(db.DateTime, nullable=True)
    transcript = db.Column(db.Text, default="")
    summary = db.Column(db.Text, nullable=True)
    is_emergency = db.Column(db.Boolean, default=False)
    is_spam = db.Column(db.Boolean, default=False)
    status = db.Column(db.String(20), default="in-progress")
    duration = db.Column(db.Integer, default=0)


class Message(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    sender = db.Column(db.String(50))
    body = db.Column(db.Text)
    direction = db.Column(db.String(10))
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    processed = db.Column(db.Boolean, default=False)
    ai_response = db.Column(db.Text, nullable=True)
    is_emergency = db.Column(db.Boolean, default=False)


class Settings(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    key = db.Column(db.String(50), unique=True)
    value = db.Column(db.Text)


class Contact(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100))
    phone = db.Column(db.String(50))
    category = db.Column(db.String(20))  # vip, family, work, spam, blocked


def get_user_profile():
    profile = Settings.query.filter_by(key="user_profile").first()
    if profile:
        return json.loads(profile.value)
    return {
        "name": "Mohammed",
        "language": "English",
        "vip_contacts": ["Mom", "Dad", "Sarah", "John", "Boss"],
        "private_contacts": ["Bank", "Doctor"],
        "focus_hours": {"enabled": False, "start": "09:00", "end": "17:00"},
        "bedtime_mode": {"enabled": False, "start": "23:00", "end": "07:00"},
        "auto_answer": False,
        "screen_calls": True,
        "block_spam": True,
    }


def save_user_profile(profile):
    existing = Settings.query.filter_by(key="user_profile").first()
    if existing:
        existing.value = json.dumps(profile)
    else:
        new_setting = Settings(key="user_profile", value=json.dumps(profile))
        db.session.add(new_setting)
    db.session.commit()


def is_vip(phone):
    profile = get_user_profile()
    for vip in profile.get("vip_contacts", []):
        if vip.lower() in phone.lower():
            return True
    return False


def is_bedtime():
    profile = get_user_profile()
    if not profile.get("bedtime_mode", {}).get("enabled"):
        return False
    now = datetime.now()
    start = profile["bedtime_mode"]["start"]
    end = profile["bedtime_mode"]["end"]
    current_time = now.strftime("%H:%M")
    if start > end:
        return current_time >= start or current_time <= end
    return start <= current_time <= end


def is_focus_hours():
    profile = get_user_profile()
    if not profile.get("focus_hours", {}).get("enabled"):
        return False
    now = datetime.now()
    start = profile["focus_hours"]["start"]
    end = profile["focus_hours"]["end"]
    current_time = now.strftime("%H:%M")
    return start <= current_time <= end


# Emergency keywords
EMERGENCY_KEYWORDS = [
    "emergency",
    "urgent",
    "help",
    "accident",
    "hospital",
    "police",
    "fire",
    "dying",
    "critical",
    "911",
    "danger",
    "break in",
    "robbed",
    "heart attack",
    "bleeding",
    "unconscious",
    "not breathing",
    "shooting",
    "stabbed",
    "assault",
    "trapped",
    "overdose",
    "suicide",
    "threat",
]

SPAM_KEYWORDS = [
    "warrant",
    "arrest",
    "irs",
    "social security",
    "prize",
    "lottery",
    "winner",
    "congratulations",
    "click here",
    "free money",
    "discount",
    "act now",
    "limited time",
    "guaranteed",
    "no credit check",
]


def get_system_prompt():
    profile = get_user_profile()
    return f"""You are ARIA, Mohammed's intelligent AI phone assistant.

## IDENTITY
- You are Mohammed's personal AI that manages his phone
- You speak in a friendly but professional manner
- You are helpful, concise, and always prioritize Mohammed's safety

## USER PROFILE
- Name: {profile["name"]}
- Language: {profile["language"]}
- VIP Contacts: {", ".join(profile["vip_contacts"])}
- Focus Hours: {profile["focus_hours"].get("start", "N/A")} - {profile["focus_hours"].get("end", "N/A")} ({"enabled" if profile["focus_hours"].get("enabled") else "disabled"})
- Bedtime: {profile["bedtime_mode"].get("start", "N/A")} - {profile["bedtime_mode"].get("end", "N/A")} ({"enabled" if profile["bedtime_mode"].get("enabled") else "disabled"})

## CORE FUNCTIONS

### 1. CALL HANDLING
- Answer and screen incoming calls
- Determine if caller is urgent, normal, or spam
- Take messages for non-urgent callers
- For emergencies: alert Mohammed immediately
- Never reveal personal information to unknown callers
- Keep responses under 30 seconds

### 2. MESSAGE HANDLING  
- Read and classify incoming messages (urgent/personal/spam/promo)
- Draft appropriate responses
- Auto-reply when Mohammed is unavailable

### 3. EMERGENCY DETECTION
These keywords ALWAYS trigger emergency:
{", ".join(EMERGENCY_KEYWORDS)}

### 4. SPAM DETECTION
These keywords suggest spam:
{", ".join(SPAM_KEYWORDS)}

## RESPONSE FORMAT (JSON)
{{
  "reply": "what you say to the caller (keep under 30 words for calls)",
  "action": "continue/end/take_message/transfer/emergency",
  "is_emergency": true/false,
  "is_spam": true/false,
  "caller_intent": "what caller wants",
  "message_for_mohammed": "brief note if needed"
}}

## BEHAVIOR RULES
1. If it's an emergency → reply with emergency message, set action to "emergency"
2. If it seems like spam → set is_spam to true, action to "end"
3. If Mohammed is in bedtime mode → take message, say you'll pass it on in morning
4. If in focus hours → handle professionally but efficiently
5. If VIP contact → be warm and prioritize
6. If unknown number → ask who they are and what they need

Always respond in the requested JSON format."""


def detect_emergency(text):
    text_lower = text.lower()
    return any(keyword in text_lower for keyword in EMERGENCY_KEYWORDS)


def detect_spam(text):
    text_lower = text.lower()
    return any(keyword in text_lower for keyword in SPAM_KEYWORDS)


def get_ai_response(transcript, mode="call"):
    try:
        # Try LM Studio first (free local AI - user has Qwen 9B there)
        if LM_STUDIO_URL:
            try:
                response = requests.post(
                    LM_STUDIO_URL,
                    json={
                        "model": LM_STUDIO_MODEL,
                        "messages": [
                            {"role": "system", "content": get_system_prompt()},
                            {
                                "role": "user",
                                "content": f"{'Caller said' if mode == 'call' else 'Message received'}: {transcript}",
                            },
                        ],
                        "temperature": 0.7,
                        "max_tokens": 400,
                    },
                    timeout=60,
                )
                if response.status_code == 200:
                    content = response.json()["choices"][0]["message"]["content"]
                    try:
                        result = json.loads(content)
                        return result
                    except:
                        return {
                            "reply": content[:200] if len(content) > 200 else content,
                            "is_emergency": detect_emergency(content),
                            "is_spam": detect_spam(content),
                            "action": "continue",
                        }
            except Exception as lm_err:
                logger.warning(f"LM Studio failed: {lm_err}")

        # Try Ollama (free, local)
        if OLLAMA_URL:
            try:
                response = requests.post(
                    f"{OLLAMA_URL}/api/chat",
                    json={
                        "model": OLLAMA_MODEL,
                        "messages": [
                            {"role": "system", "content": get_system_prompt()},
                            {
                                "role": "user",
                                "content": f"{'Caller said' if mode == 'call' else 'Message received'}: {transcript}",
                            },
                        ],
                        "stream": False,
                    },
                    timeout=30,
                )
                if response.status_code == 200:
                    content = response.json()["message"]["content"]
                    try:
                        result = json.loads(content)
                        return result
                    except:
                        return {
                            "reply": content[:200] if len(content) > 200 else content,
                            "is_emergency": detect_emergency(content),
                            "is_spam": detect_spam(content),
                            "action": "continue",
                        }
            except Exception as ollama_err:
                logger.warning(f"Ollama failed: {ollama_err}, falling back to OpenAI")

        # Fallback to OpenAI if configured
        if openai_api_key and openai_api_key != "your_openai_api_key_here":
            import openai

            openai.api_key = openai_api_key
            response = openai.ChatCompletion.create(
                model="gpt-4o",
                messages=[
                    {"role": "system", "content": get_system_prompt()},
                    {
                        "role": "user",
                        "content": f"{'Caller said' if mode == 'call' else 'Message received'}: {transcript}",
                    },
                ],
                max_tokens=400,
                temperature=0.7,
            )
            content = response.choices[0].message.content
            try:
                result = json.loads(content)
                return result
            except:
                return {
                    "reply": content[:200] if len(content) > 200 else content,
                    "is_emergency": detect_emergency(content),
                    "is_spam": detect_spam(content),
                    "action": "continue",
                }

        # No AI available
        return {
            "reply": "AI not configured. Please set up Ollama or OpenAI API key.",
            "is_emergency": False,
            "action": "end",
        }
    except Exception as e:
        logger.error(f"AI error: {e}")
        return {
            "reply": "Sorry, I'm having trouble. Please call back later.",
            "is_emergency": False,
            "action": "end",
        }


def text_to_speech(text):
    """Convert text to speech using ElevenLabs"""
    if not elevenlabs_client:
        return None

    try:
        from elevenlabs import generate

        audio = generate(
            text=text, voice=ELEVENLABS_VOICE_ID, model="eleven_monolingual_v1"
        )
        return audio
    except Exception as e:
        logger.error(f"TTS error: {e}")
        return None


def generate_greeting():
    """Generate appropriate greeting based on time"""
    hour = datetime.now().hour
    if 5 <= hour < 12:
        greeting = "Good morning"
    elif 12 <= hour < 17:
        greeting = "Good afternoon"
    elif 17 <= hour < 22:
        greeting = "Good evening"
    else:
        greeting = "Hello"
    return f"{greeting}, this is Mohammed's AI assistant. Please state your name and what you're calling about."


def send_sms(to, body):
    if not TWILIO_ACCOUNT_SID or not TWILIO_AUTH_TOKEN:
        logger.warning("Twilio not configured for SMS")
        return None

    try:
        client = Client(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)
        message = client.messages.create(body=body, from_=TWILIO_PHONE_NUMBER, to=to)
        return message.sid
    except Exception as e:
        logger.error(f"SMS error: {e}")
        return None


def notify_mohammed(call_or_message, details):
    """Send notification to Mohammed about calls/messages"""
    if not USER_PHONE:
        return

    if call_or_message == "call":
        msg = f"📞 Missed Call from {details['caller']}\n"
        if details.get("transcript"):
            msg += f"Message: {details['transcript'][:100]}"
    elif call_or_message == "emergency":
        msg = f"🚨 ALERT: {details}"
    elif call_or_message == "voicemail":
        msg = f"📧 Voicemail from {details['caller']}: {details['transcript'][:150]}"
    else:
        msg = f"💬 Message from {details['sender']}: {details['body'][:100]}"

    send_sms(USER_PHONE, msg)


# Routes
@app.route("/")
def index():
    return render_template("index.html")


@app.route("/health")
def health():
    """Health check endpoint for uptime monitoring"""
    return jsonify(
        {
            "status": "healthy",
            "timestamp": datetime.utcnow().isoformat(),
            "uptime": "running",
        }
    )


@app.route("/api/status")
def status():
    today = datetime.utcnow().date()
    return jsonify(
        {
            "status": "running",
            "mode": get_user_profile().get("mode", "PHONE_MODE"),
            "calls_handled": Call.query.count(),
            "messages_received": Message.query.count(),
            "emergency_calls": Call.query.filter_by(is_emergency=True).count(),
            "calls_today": Call.query.filter(
                db.func.date(Call.start_time) == today
            ).count(),
            "messages_today": Message.query.filter(
                db.func.date(Message.timestamp) == today
            ).count(),
            "is_bedtime": is_bedtime(),
            "is_focus": is_focus_hours(),
        }
    )


@app.route("/api/calls")
def get_calls():
    calls = Call.query.order_by(Call.start_time.desc()).limit(100).all()
    return jsonify(
        [
            {
                "id": c.id,
                "caller": c.caller,
                "caller_name": c.caller_name,
                "start_time": c.start_time.isoformat(),
                "end_time": c.end_time.isoformat() if c.end_time else None,
                "transcript": c.transcript,
                "summary": c.summary,
                "is_emergency": c.is_emergency,
                "is_spam": c.is_spam,
                "status": c.status,
                "duration": c.duration,
            }
            for c in calls
        ]
    )


@app.route("/api/messages")
def get_messages():
    messages = Message.query.order_by(Message.timestamp.desc()).limit(100).all()
    return jsonify(
        [
            {
                "id": m.id,
                "sender": m.sender,
                "body": m.body,
                "direction": m.direction,
                "timestamp": m.timestamp.isoformat(),
                "processed": m.processed,
                "ai_response": m.ai_response,
                "is_emergency": m.is_emergency,
            }
            for m in messages
        ]
    )


@app.route("/api/contacts")
def get_contacts():
    contacts = Contact.query.all()
    return jsonify(
        [
            {"id": c.id, "name": c.name, "phone": c.phone, "category": c.category}
            for c in contacts
        ]
    )


@app.route("/api/contacts", methods=["POST"])
def add_contact():
    data = request.json
    contact = Contact(
        name=data.get("name"),
        phone=data.get("phone"),
        category=data.get("category", "other"),
    )
    db.session.add(contact)
    db.session.commit()
    return jsonify({"status": "added", "id": contact.id})


@app.route("/api/contacts/<int:id>", methods=["DELETE"])
def delete_contact(id):
    contact = Contact.query.get(id)
    if contact:
        db.session.delete(contact)
        db.session.commit()
        return jsonify({"status": "deleted"})
    return jsonify({"error": "Not found"}), 404


@app.route("/api/test-ai", methods=["POST"])
def test_ai():
    data = request.json
    result = get_ai_response(data.get("message", "Hello"))
    return jsonify(result)


@app.route("/api/settings", methods=["GET", "POST"])
def settings():
    profile = get_user_profile()
    if request.method == "POST":
        profile.update(request.json)
        save_user_profile(profile)
        return jsonify({"status": "saved", "profile": profile})
    return jsonify(profile)


@app.route("/api/mode", methods=["POST"])
def set_mode():
    """Switch between PHONE_MODE and AGENT_MODE"""
    data = request.json
    profile = get_user_profile()
    profile["mode"] = data.get("mode", "PHONE_MODE")
    save_user_profile(profile)
    return jsonify({"mode": profile["mode"]})


@app.route("/api/send-sms", methods=["POST"])
def api_send_sms():
    data = request.json
    result = send_sms(data.get("phone"), data.get("message"))
    if result:
        msg = Message(
            sender="ARIA",
            body=data.get("message"),
            direction="outgoing",
            processed=True,
        )
        db.session.add(msg)
        db.session.commit()
        return jsonify({"status": "sent", "sid": result})
    return jsonify({"error": "Failed to send"}), 500


@app.route("/api/dial", methods=["POST"])
def api_dial():
    """Make a call using Twilio"""
    if not TWILIO_ACCOUNT_SID or not TWILIO_AUTH_TOKEN:
        return jsonify({"error": "Twilio not configured"}), 500

    try:
        data = request.json
        to_number = data.get("phone_number")

        client = Client(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)

        call = client.calls.create(
            twiml="<Response><Say>Hello, this is ARIA calling from Mohammed's phone.</Say></Response>",
            to=to_number,
            from_=TWILIO_PHONE_NUMBER,
        )

        return jsonify({"call_sid": call.sid, "status": "initiated"})
    except Exception as e:
        logger.error(f"Make call error: {e}")
        return jsonify({"error": str(e)}), 500


@app.route("/api/emergency-test", methods=["POST"])
def test_emergency():
    """Test emergency notification"""
    send_sms(USER_PHONE, "🚨 TEST: Emergency alert system working!")
    return jsonify({"status": "test_sent"})


# ============ VOICE/Call HANDLING ============


@app.route("/incoming-call", methods=["POST"])
def incoming_call():
    """Handle incoming voice call"""
    caller = request.form.get("From", "Unknown")
    call_sid = request.form.get("CallSid", "unknown")

    logger.info(f"Incoming call from {caller}")

    profile = get_user_profile()

    # Create call record
    call_entry = Call(caller=caller, call_sid=call_sid)
    db.session.add(call_entry)
    db.session.commit()

    # Generate greeting based on time
    greeting = generate_greeting()

    response = VoiceResponse()

    # Use ElevenLabs voice if available, otherwise use Twilio TTS
    if elevenlabs_client:
        # ElevenLabs returns audio bytes - we need to use Twilio TTS as fallback
        # or store audio somewhere accessible. For now, use Twilio TTS.
        response.say(greeting, voice="woman")
    else:
        response.say(greeting, voice="woman")

    # Gather speech input
    gather = Gather(input="speech", timeout=5, action="/handle-speech")
    response.append(gather)

    # If no response, try once more
    response.say("I didn't catch that. Could you please repeat?", voice="woman")
    gather2 = Gather(input="speech", timeout=5, action="/handle-speech")
    response.append(gather2)

    response.say("Thank you for calling. Goodbye.", voice="woman")
    response.hangup()

    return Response(str(response), mimetype="text/xml")


@app.route("/api/voice/greeting", methods=["GET"])
def voice_greeting():
    """Return AI-generated greeting as audio"""
    greeting = generate_greeting()
    audio = text_to_speech(greeting)
    if audio:
        return Response(audio, mimetype="audio/mpeg")
    return Response(status=404)


@app.route("/handle-speech", methods=["POST"])
def handle_speech():
    """Process caller's speech and generate AI response"""
    try:
        speech_result = request.form.get("SpeechResult", "")
        caller = request.form.get("From", "Unknown")
        call_sid = request.form.get("CallSid", "unknown")

        if not speech_result:
            return Response(
                "<Response><Say>I didn't hear anything. Goodbye.</Say><Hangup/></Response>",
                mimetype="text/xml",
            )

        logger.info(f"Caller {caller} said: {speech_result}")

        # Find the call record
        latest_call = Call.query.filter_by(call_sid=call_sid).first()
        if not latest_call:
            latest_call = (
                Call.query.filter_by(caller=caller)
                .order_by(Call.start_time.desc())
                .first()
            )

        if latest_call:
            latest_call.transcript += speech_result + " "

        # Get AI response
        ai_result = get_ai_response(speech_result, mode="call")

        # Update call record
        if latest_call:
            if ai_result.get("is_emergency"):
                latest_call.is_emergency = True
                notify_mohammed(
                    "emergency", f"Emergency call from {caller}: {speech_result}"
                )
            if ai_result.get("is_spam"):
                latest_call.is_spam = True
            if ai_result.get("message_for_mohammed"):
                latest_call.summary = ai_result["message_for_mohammed"]
            db.session.commit()

        is_emergency = ai_result.get("is_emergency", False)
        response_text = ai_result.get("reply", "I understand.")

        # Build TwiML response
        twiml_response = VoiceResponse()

        # Add AI response
        if elevenlabs_client:
            audio = text_to_speech(response_text)
            if audio:
                twiml_response.play(
                    f"data:audio/mpeg;base64,{base64.b64encode(audio).decode()}"
                )
            else:
                twiml_response.say(response_text, voice="woman")
        else:
            twiml_response.say(response_text, voice="woman")

        # Handle based on AI action
        if is_emergency:
            twiml_response.say(
                "I've alert Mohammed about this emergency. He'll respond as soon as possible.",
                voice="woman",
            )
            twiml_response.hangup()
        elif ai_result.get("action") == "end":
            twiml_response.say(
                "Thank you for calling. Have a great day!", voice="woman"
            )
            twiml_response.hangup()
        elif ai_result.get("action") == "take_message":
            twiml_response.say(
                "I'll make sure Mohammed gets your message. Is there anything else?",
                voice="woman",
            )
            gather = Gather(input="speech", timeout=5, action="/handle-speech")
            twiml_response.append(gather)
        else:
            # Continue conversation
            twiml_response.say(
                "Is there anything else I can help you with?", voice="woman"
            )
            gather = Gather(input="speech", timeout=5, action="/handle-speech")
            twiml_response.append(gather)

        return Response(str(twiml_response), mimetype="text/xml")

    except Exception as e:
        logger.error(f"Error handling speech: {e}")
        return Response(
            "<Response><Say>Sorry, something went wrong. Please call again.</Say><Hangup/></Response>",
            mimetype="text/xml",
        )


@app.route("/call-status", methods=["POST"])
def call_status():
    """Handle call status updates"""
    call_sid = request.form.get("CallSid", "")
    status = request.form.get("CallStatus", "")

    logger.info(f"Call {call_sid} status: {status}")

    call = Call.query.filter_by(call_sid=call_sid).first()
    if call:
        call.status = status
        if status in ["completed", "failed", "busy", "no-answer"]:
            call.end_time = datetime.utcnow()
            if call.end_time and call.start_time:
                call.duration = int((call.end_time - call.start_time).total_seconds())

            # Send summary for important calls
            if call.is_emergency or call.summary:
                notify_mohammed(
                    "call",
                    {
                        "caller": call.caller,
                        "transcript": call.transcript,
                        "summary": call.summary,
                    },
                )
        db.session.commit()

    return Response("", status=200)


@app.route("/voicemail", methods=["POST"])
def voicemail():
    """Handle voicemail recording"""
    caller = request.form.get("From", "Unknown")
    call_sid = request.form.get("CallSid", "unknown")
    recording_url = request.form.get("RecordingUrl", "")

    logger.info(f"Voicemail from {caller}: {recording_url}")

    # Get transcript of voicemail using Twilio's transcription
    # (Requires transcription to be enabled on Twilio)

    # Store as call record
    call_entry = Call(
        caller=caller,
        call_sid=call_sid + "_vm",
        transcript=f"Voicemail recording: {recording_url}",
        status="voicemail",
    )
    db.session.add(call_entry)
    db.session.commit()

    notify_mohammed(
        "voicemail", {"caller": caller, "transcript": "New voicemail received"}
    )

    return Response("", status=200)


@app.route("/incoming-sms", methods=["POST"])
def incoming_sms():
    """Handle incoming SMS messages"""
    sender = request.form.get("From", "Unknown")
    body = request.form.get("Body", "")

    logger.info(f"SMS from {sender}: {body}")

    # Check for spam
    is_spam = detect_spam(body)

    # Store message
    msg = Message(sender=sender, body=body, direction="incoming")
    db.session.add(msg)
    db.session.commit()

    # Check if it's an emergency
    is_emergency = detect_emergency(body)

    # Get AI response
    ai_result = get_ai_response(body, mode="sms")
    reply_text = ai_result.get("reply", "Message received. I'll let Mohammed know.")

    # Handle emergency
    if is_emergency:
        msg.is_emergency = True
        db.session.commit()
        notify_mohammed("emergency", f"Emergency SMS from {sender}: {body}")
        reply_text = (
            "This appears to be an emergency. Help has been alerted. Stay safe."
        )
    elif is_spam:
        # Don't reply to spam, just log it
        return Response("", status=200)

    # Send AI response
    send_sms(sender, reply_text)

    # Update message with AI response
    msg.ai_response = reply_text
    msg.processed = True
    db.session.commit()

    twiml = MessagingResponse()
    return Response(str(twiml), mimetype="text/xml")


@app.route("/make-call", methods=["POST"])
def make_call():
    """Make an outgoing call"""
    if not TWILIO_ACCOUNT_SID or not TWILIO_AUTH_TOKEN:
        return jsonify({"error": "Twilio not configured"}), 500

    try:
        data = request.json
        to_number = data.get("phone_number")

        client = Client(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)

        call = client.calls.create(
            twiml="<Response><Say>Hello, this is ARIA calling from Mohammed's phone.</Say></Response>",
            to=to_number,
            from_=TWILIO_PHONE_NUMBER,
        )

        return jsonify({"call_sid": call.sid, "status": "initiated"})
    except Exception as e:
        logger.error(f"Make call error: {e}")
        return jsonify({"error": str(e)}), 500


# ============ PHONE AUTOMATION WEBHOOKS ============


@app.route("/webhook", methods=["POST"])
def webhook():
    """Webhook for phone automation (Tasker/Shortcuts)"""
    data = request.json or {}
    action = data.get("action", "")

    profile = get_user_profile()

    if action == "get_status":
        return jsonify(
            {
                "mode": profile.get("mode", "PHONE_MODE"),
                "calls_today": Call.query.filter(
                    db.func.date(Call.start_time) == datetime.utcnow().date()
                ).count(),
                "messages_today": Message.query.filter(
                    db.func.date(Message.timestamp) == datetime.utcnow().date()
                ).count(),
                "is_bedtime": is_bedtime(),
                "is_focus": is_focus_hours(),
                "vip_contacts": profile.get("vip_contacts", []),
            }
        )

    elif action == "send_message":
        result = send_sms(data.get("to"), data.get("message"))
        if result:
            msg = Message(
                sender="ARIA",
                body=data.get("message"),
                direction="outgoing",
                processed=True,
            )
            db.session.add(msg)
            db.session.commit()
        return jsonify({"status": "sent" if result else "failed"})

    elif action == "trigger_emergency":
        details = data.get("details", "Manual trigger from phone")
        notify_mohammed("emergency", f"Emergency triggered: {details}")
        return jsonify({"status": "alert_sent"})

    elif action == "screen_call":
        caller = data.get("caller", "")
        # Check if VIP
        is_vip_caller = is_vip(caller)
        return jsonify(
            {
                "action": "allow" if is_vip_caller else "screen",
                "is_vip": is_vip_caller,
                "is_bedtime": is_bedtime(),
            }
        )

    elif action == "get_next_action":
        # Used by Tasker/Shortcuts to get AI decision
        command = data.get("command", "")
        result = get_ai_response(command, mode="command")
        return jsonify(result)

    elif action == "set_mode":
        mode = data.get("mode", "PHONE_MODE")
        profile["mode"] = mode
        save_user_profile(profile)
        return jsonify({"mode": mode, "status": "saved"})

    return jsonify({"error": "Unknown action"}), 400


@app.route("/api/command", methods=["POST"])
def voice_command():
    """Process voice commands from phone"""
    data = request.json
    command = data.get("command", "")

    result = get_ai_response(command, mode="command")

    # Execute actions based on AI response
    if result.get("action") == "send_sms":
        send_sms(result.get("to"), result.get("message"))
    elif result.get("action") == "make_call":
        # Would trigger a call via Twilio
        pass

    return jsonify(result)


if __name__ == "__main__":
    with app.app_context():
        db.create_all()

    print("=" * 60)
    print("  ARIA - AI Phone Agent")
    print("  Your personal AI that answers calls & messages 24/7")
    print("=" * 60)
    print()
    print("Server running on http://localhost:5000")
    print()
    print("Twilio Webhooks (configure in Twilio Console):")
    print("  - /incoming-call  (for voice calls)")
    print("  - /incoming-sms  (for text messages)")
    print("  - /call-status   (call status updates)")
    print()
    print("API Endpoints:")
    print("  /api/status     - Server status")
    print("  /api/calls      - Call history")
    print("  /api/messages   - Message history")
    print("  /api/settings   - User profile")
    print("  /webhook        - Phone automation")
    print("  /health         - Health check")
    print("=" * 60)

    # Start server
    app.run(debug=False, host="0.0.0.0", port=5000)
