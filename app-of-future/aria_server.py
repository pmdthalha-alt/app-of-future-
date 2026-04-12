import os
import json
import time
import threading
from datetime import datetime
from functools import wraps
from typing import Any, Optional
from flask import Flask, request, jsonify, Response, render_template
from flask_cors import CORS
from twilio.twiml.voice_response import VoiceResponse, Gather, Say
from twilio.rest import Client
import requests
from elevenlabs import generate, play, set_api_key
from dotenv import load_dotenv
import logging

load_dotenv()

logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

app = Flask(__name__)
CORS(app)

# Configuration with validation
LM_STUDIO_URL = os.getenv("LM_STUDIO_URL", "http://localhost:1234/v1/chat/completions")
LM_STUDIO_MODEL = os.getenv("LM_STUDIO_MODEL", "qwen2.5")
OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3")
openai_api_key = os.getenv("OPENAI_API_KEY", "")

ELEVENLABS_API_KEY = os.getenv("ELEVENLABS_API_KEY")
TWILIO_ACCOUNT_SID = os.getenv("TWILIO_ACCOUNT_SID")
TWILIO_AUTH_TOKEN = os.getenv("TWILIO_AUTH_TOKEN")
TWILIO_PHONE_NUMBER = os.getenv("TWILIO_PHONE_NUMBER")
USER_PHONE = os.getenv("USER_PHONE")

if ELEVENLABS_API_KEY:
    set_api_key(ELEVENLABS_API_KEY)

# Thread-safe storage
call_log: list[dict[str, Any]] = []
emergency_contacts: list[str] = []
current_call_id: Optional[str] = None
_call_lock = threading.Lock()

USER_PROFILE = {
    "name": "Mohammed",
    "language": "English",
    "vip_contacts": ["Mom", "Dad", "Sarah", "John", "Boss"],
    "private_contacts": ["Bank", "Doctor"],
    "focus_hours": {"enabled": False, "start": "09:00", "end": "17:00"},
    "bedtime_mode": {"enabled": False, "start": "23:00", "end": "07:00"},
}

EMERGENCY_KEYWORDS = frozenset(
    [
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
    ]
)

SYSTEM_PROMPT = f"""You are ARIA, Mohammed's AI phone assistant. You answer his phone professionally.

IMPORTANT RULES:
1. Be polite, brief, and professional
2. Ask the caller what they need
3. If it's an emergency, say "This is an emergency, I'm alerting Mohammed now"
4. If it's not urgent, take a message and say "I'll let Mohammed know"
5. Never reveal personal info about Mohammed to callers
6. Keep responses under 30 seconds of audio

User profile:
- Name: Mohammed
- VIP contacts: {", ".join(USER_PROFILE["vip_contacts"])}
- Language: English

Emergency detection: If caller mentions any of these, mark as emergency:
{", ".join(EMERGENCY_KEYWORDS)}

Response format (JSON):
{{
  "reply": "what ARIA says to caller",
  "is_emergency": true/false,
  "action": "continue/end/transfer"
}}
"""


def require_twilio(f):
    """Decorator to check Twilio configuration"""

    @wraps(f)
    def decorated(*args, **kwargs):
        if not TWILIO_ACCOUNT_SID or not TWILIO_AUTH_TOKEN:
            return jsonify({"error": "Twilio not configured"}), 500
        return f(*args, **kwargs)

    return decorated


def detect_emergency(text: str) -> bool:
    text_lower = text.lower()
    return any(keyword in text_lower for keyword in EMERGENCY_KEYWORDS)


def get_ai_response(transcript):
    try:
        # Try LM Studio first (free local AI)
        if LM_STUDIO_URL:
            try:
                response = requests.post(
                    LM_STUDIO_URL,
                    json={
                        "model": LM_STUDIO_MODEL,
                        "messages": [
                            {"role": "system", "content": SYSTEM_PROMPT},
                            {"role": "user", "content": f"Caller said: {transcript}"},
                        ],
                        "temperature": 0.7,
                        "max_tokens": 300,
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
                            "reply": content[:200],
                            "is_emergency": detect_emergency(content),
                            "action": "continue",
                        }
            except Exception as lm_err:
                logger.warning(f"LM Studio error: {lm_err}")

        # Try Ollama (free)
        if OLLAMA_URL:
            try:
                response = requests.post(
                    f"{OLLAMA_URL}/api/chat",
                    json={
                        "model": OLLAMA_MODEL,
                        "messages": [
                            {"role": "system", "content": SYSTEM_PROMPT},
                            {"role": "user", "content": f"Caller said: {transcript}"},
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
                            "reply": content[:200],
                            "is_emergency": detect_emergency(content),
                            "action": "continue",
                        }
            except Exception as ollama_err:
                logger.warning(f"Ollama error: {ollama_err}")

        # Fallback to OpenAI if configured
        if openai_api_key and openai_api_key != "your_openai_api_key_here":
            import openai

            openai.api_key = openai_api_key
            response = openai.ChatCompletion.create(
                model="gpt-4o",
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": f"Caller said: {transcript}"},
                ],
                max_tokens=300,
                temperature=0.7,
            )
            content = response.choices[0].message.content
            try:
                result = json.loads(content)
                return result
            except:
                return {
                    "reply": content[:200],
                    "is_emergency": detect_emergency(content),
                    "action": "continue",
                }

        # No AI configured
        return {
            "reply": "AI not configured. Please set up Ollama or OpenAI.",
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


def text_to_speech(text, voice_id="Rachel"):
    try:
        audio = generate(text=text, voice=voice_id, model="eleven_monolingual_v1")
        return audio
    except Exception as e:
        logger.error(f"TTS error: {e}")
        return None


def send_emergency_sms(caller_info, transcript, ai_response):
    if not TWILIO_ACCOUNT_SID or not TWILIO_AUTH_TOKEN:
        logger.warning("Twilio not configured for SMS")
        return

    try:
        client = Client(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)

        message_text = f"🚨 EMERGENCY CALL ALERT\n\nCaller: {caller_info}\n\nTranscript:\n{transcript}\n\nARIA Response:\n{ai_response}"

        message = client.messages.create(
            body=message, from_=TWILIO_PHONE_NUMBER, to=USER_PHONE
        )
        logger.info(f"Emergency SMS sent: {message.sid}")
    except Exception as e:
        logger.error(f"SMS error: {e}")


def send_notification(message):
    if not TWILIO_ACCOUNT_SID or not TWILIO_AUTH_TOKEN:
        logger.warning("Twilio not configured")
        return

    try:
        client = Client(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)
        client.messages.create(body=message, from_=TWILIO_PHONE_NUMBER, to=USER_PHONE)
    except Exception as e:
        logger.error(f"Notification error: {e}")


# Routes
@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/status")
def status():
    return jsonify(
        {
            "status": "running",
            "calls_handled": len(call_log),
            "last_call": call_log[-1] if call_log else None,
        }
    )


@app.route("/api/calls")
def get_calls():
    return jsonify({"calls": call_log})


@app.route("/api/test-ai", methods=["POST"])
def test_ai():
    data = request.json
    result = get_ai_response(data.get("message", "Hello"))
    return jsonify(result)


@app.route("/api/settings", methods=["GET", "POST"])
def settings():
    global USER_PROFILE
    if request.method == "POST":
        USER_PROFILE.update(request.json)
        return jsonify({"status": "saved"})
    return jsonify(USER_PROFILE)


# Twilio webhook endpoints
@app.route("/incoming-sms", methods=["POST"])
def incoming_sms():
    global current_call_id

    try:
        caller = request.form.get("From", "Unknown")
        message_body = request.form.get("Body", "")
        message_sid = request.form.get("MessageSid", "unknown")

        logger.info(f"Incoming SMS from {caller}: {message_body}")

        # Initialize message log (treat SMS as mini-call)
        message_entry = {
            "call_id": message_sid,
            "caller": caller,
            "type": "sms",
            "start_time": datetime.now().isoformat(),
            "transcript": message_body,
            "ai_responses": [],
            "is_emergency": False,
        }
        call_log.append(message_entry)

        # Get AI response for SMS
        ai_result = get_ai_response(f"SMS from {caller}: {message_body}")

        # Update log
        message_entry["ai_responses"].append(
            {
                "timestamp": datetime.now().isoformat(),
                "sms_text": message_body,
                "ai_reply": ai_result.get("reply", ""),
            }
        )

        if ai_result.get("is_emergency"):
            message_entry["is_emergency"] = True
            send_emergency_sms(caller, message_body, ai_result.get("reply", ""))

        # Auto-reply if not emergency/blocked
        reply_text = ai_result.get("reply", "")
        should_reply = True  # TODO: check settings/blocklist

        if should_reply and reply_text:
            client = Client(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)
            message = client.messages.create(
                body=reply_text[:160],  # SMS limit
                from_=TWILIO_PHONE_NUMBER,
                to=caller,
            )
            logger.info(f"SMS reply sent: {message.sid}")
            message_entry["reply_sent"] = message.sid

        return Response("OK", mimetype="text/plain", status=200)

    except Exception as e:
        logger.error(f"SMS handling error: {e}")
        return Response("Error", status=500)


@app.route("/incoming-call", methods=["POST"])
def incoming_call():
    global current_call_id

    caller = request.form.get("From", "Unknown")
    call_sid = request.form.get("CallSid", "unknown")
    current_call_id = call_sid

    logger.info(f"Incoming call from {caller}")

    # Initialize call log
    call_entry = {
        "call_id": call_sid,
        "caller": caller,
        "start_time": datetime.now().isoformat(),
        "transcript": "",
        "ai_responses": [],
        "is_emergency": False,
    }
    call_log.append(call_entry)

    # Create TwiML response
    response = VoiceResponse()

    # Greet the caller
    response.say(
        "Hello, this is Mohammed's AI assistant. Please state your name and what you need.",
        voice="woman",
    )

    # Gather speech input
    gather = Gather(input="speech", timeout=5, action="/handle-speech")
    response.append(gather)

    # If no input, try again
    response.say("I didn't catch that. Please try again.", voice="woman")
    gather2 = Gather(input="speech", timeout=5, action="/handle-speech")
    response.append(gather2)

    response.say("Thank you for calling. Goodbye.", voice="woman")
    response.hangup()

    return Response(str(response), mimetype="text/xml")


@app.route("/handle-speech", methods=["POST"])
def handle_speech():
    global current_call_id

    try:
        # Get speech result
        speech_result = request.form.get("SpeechResult", "")
        caller = request.form.get("From", "Unknown")

        if not speech_result:
            return Response(
                "<Response><Say>I didn't hear anything. Goodbye.</Say></Response>",
                mimetype="text/xml",
            )

        logger.info(f"Caller said: {speech_result}")

        # Update call log
        if call_log and call_log[-1]["call_id"] == current_call_id:
            call_log[-1]["transcript"] += speech_result + " "

        # Get AI response
        ai_result = get_ai_response(speech_result)

        if call_log and call_log[-1]["call_id"] == current_call_id:
            call_log[-1]["ai_responses"].append(
                {
                    "timestamp": datetime.now().isoformat(),
                    "caller_speech": speech_result,
                    "ai_reply": ai_result.get("reply", ""),
                }
            )

            if ai_result.get("is_emergency"):
                call_log[-1]["is_emergency"] = True

        # Check if it's an emergency
        is_emergency = ai_result.get("is_emergency", False)

        # Generate TTS response
        response_text = ai_result.get("reply", "I understand.")

        # Create TwiML response
        twiml_response = VoiceResponse()

        # Say the AI response
        twiml_response.say(response_text, voice="woman")

        if is_emergency:
            # Send emergency notification immediately
            send_emergency_sms(caller, speech_result, response_text)
            twiml_response.say(
                "I've alerted Mohammed about this emergency. He'll call you back shortly.",
                voice="woman",
            )
            twiml_response.hangup()
        else:
            # Continue conversation
            if ai_result.get("action") == "end":
                twiml_response.say("Thank you for calling. Goodbye.", voice="woman")
                twiml_response.hangup()
            else:
                # Ask if they need anything else
                gather = Gather(input="speech", timeout=5, action="/handle-speech")
                twiml_response.append(gather)
                twiml_response.say("Is there anything else?", voice="woman")

        return Response(str(twiml_response), mimetype="text/xml")

    except Exception as e:
        logger.error(f"Error handling speech: {e}")
        return Response(
            "<Response><Say>Sorry, something went wrong. Please call again.</Say><Hangup/></Response>",
            mimetype="text/xml",
        )


@app.route("/call-status", methods=["POST"])
def call_status():
    call_sid = request.form.get("CallSid", "")
    status = request.form.get("CallStatus", "")

    logger.info(f"Call {call_sid} status: {status}")

    # Update call log with end time
    for call in call_log:
        if call["call_id"] == call_sid:
            call["end_time"] = datetime.now().isoformat()
            call["status"] = status

            # If emergency, send final summary
            if call["is_emergency"]:
                summary = f"🚨 EMERGENCY CALL SUMMARY\n\nCaller: {call['caller']}\n\nFull Transcript:\n{call['transcript']}\n\nAI Responses:\n"
                for resp in call["ai_responses"]:
                    summary += f"- Caller: {resp['caller_speech']}\n  ARIA: {resp['ai_reply']}\n"
                send_notification(summary)
            break

    return Response("", status=200)


@app.route("/shutdown", methods=["POST"])
def shutdown():
    """Graceful shutdown endpoint for stop button"""
    try:
        logger.info("Shutdown requested via API")

        # Send final status if active
        if call_log and any(c.get("end_time") is None for c in call_log):
            active_summary = "Shutting down ARIA. Active calls:\n" + "\n".join(
                [
                    f"{c['caller']}: {c.get('transcript', 'ongoing')}"
                    for c in call_log
                    if c.get("end_time") is None
                ]
            )
            send_notification(active_summary)

        return jsonify({"status": "shutting down"})
    except Exception as e:
        logger.error(f"Shutdown error: {e}")
        return jsonify({"error": str(e)}), 500
    finally:
        import sys

        sys.exit(0)


@app.route("/make-call", methods=["POST"])
def make_call():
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


if __name__ == "__main__":
    print("=" * 50)
    print("ARIA - AI Phone Agent")
    print("=" * 50)
    print("Server running on http://localhost:3000")
    print("\nTwilio endpoints:")
    print("  /incoming-call - Twilio webhook for incoming calls")
    print("  /handle-speech - Handles caller speech")
    print("  /call-status - Call status updates")
    print("\nAPI endpoints:")
    print("  /api/status - Server status")
    print("  /api/calls - Call history")
    print("  /api/test-ai - Test AI response")
    print("  /api/settings - User settings")
    print("  /api/make-call - Make outgoing call")
    print("  /incoming-sms - Twilio SMS webhook")
    print("=" * 50)

    app.run(debug=True, host="0.0.0.0", port=5000)
