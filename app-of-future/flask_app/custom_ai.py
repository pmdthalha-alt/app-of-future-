import json
import os
import logging
import requests
from pathlib import Path
from dotenv import load_dotenv

flask_app_dir = Path(__file__).resolve().parent
project_dir = flask_app_dir.parent
env_path = project_dir / ".env"

if env_path.exists():
    load_dotenv(env_path)
else:
    load_dotenv()

logger = logging.getLogger(__name__)


def get_ai_response(
    message,
    interaction_type="command",
    known_contact=False,
    contact_name="",
    user_name="Mohammed",
    agent_name="ARIA",
):
    """
    AI engine for ARIA phone agent.
    Tries: 1) OpenAI API 2) LM Studio (local) 3) Ollama (local) 4) Rule-based fallback
    """

    system_prompt = f"""You are {agent_name}, personal AI phone assistant for {user_name}.

Interaction type: {interaction_type}
Known contact: {known_contact} ({contact_name})

Respond ONLY with valid JSON (no markdown, no explanations):
{{
    "reply": "short spoken response (under 100 chars)",
    "action": "continue|take_message|end|block|ignore",
    "summary": "brief summary for owner",
    "classification": "urgent|normal|spam|blocked",
    "is_emergency": true|false,
    "is_spam": true|false,
    "caller_intent": "what caller wants",
    "should_block": true|false,
    "provider": "llm"
}}

Rules:
- Keep replies SHORT (under 100 chars)
- Unknown callers should be blocked if configured
- Emergency keywords always get urgent classification
- Block obvious spam calls/messages"""

    user_prompt = f"Interaction type: {interaction_type}\nMessage: {message}"

    # Try OpenAI first (using API key from .env)
    openai_key = os.getenv("OPENAI_API_KEY", "")
    if openai_key and openai_key != "your_openai_api_key_here":
        try:
            response = requests.post(
                "https://api.openai.com/v1/chat/completions",
                headers={
                    "Authorization": f"Bearer {openai_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": "gpt-4o-mini",
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                    "temperature": 0.3,
                    "max_tokens": 2000,
                },
                timeout=30,
            )
            if response.status_code == 200:
                content = response.json()["choices"][0]["message"]["content"]
                result = parse_json_response(content)
                if result:
                    result["provider"] = "openai"
                    return result
            else:
                logger.warning(
                    f"OpenAI API error: {response.status_code} - {response.text}"
                )
        except requests.RequestException as e:
            logger.warning(f"OpenAI request error: {e}")

    # Try LM Studio first (free local AI - best option)
    lm_studio_url = os.getenv(
        "LM_STUDIO_URL", "http://localhost:1234/v1/chat/completions"
    )
    lm_studio_model = os.getenv("LM_STUDIO_MODEL", "qwen2.5")

    try:
        if "localhost" in lm_studio_url:
            response = requests.post(
                lm_studio_url,
                json={
                    "model": lm_studio_model,
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                    "temperature": 0.3,
                    "max_tokens": 300,
                },
                timeout=30,
            )
            if response.status_code == 200:
                content = response.json()["choices"][0]["message"]["content"]
                result = parse_json_response(content)
                if result:
                    result["provider"] = "lmstudio"
                    return result
    except requests.RequestException as e:
        logger.warning(f"LM Studio error: {e}")

    # Try Ollama (free local AI)
    ollama_url = os.getenv("OLLAMA_URL", "http://localhost:11434")
    ollama_model = os.getenv("OLLAMA_MODEL", "llama3")

    try:
        response = requests.post(
            f"{ollama_url}/api/chat",
            json={
                "model": ollama_model,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                "stream": False,
            },
            timeout=30,
        )
        if response.status_code == 200:
            content = response.json()["message"]["content"]
            result = parse_json_response(content)
            if result:
                result["provider"] = "ollama"
                return result
    except requests.RequestException as e:
        logger.warning(f"Ollama error: {e}")

    # Try free local API
    try:
        response = requests.post(
            "http://localhost:5001/api/ai/chat",
            json={
                "message": message,
                "type": interaction_type,
                "known_contact": known_contact,
                "contact_name": contact_name,
                "user_name": user_name,
                "agent_name": agent_name,
            },
            timeout=10,
        )
        if response.status_code == 200:
            result = response.json()
            result["provider"] = "free_local_api"
            return result
    except:
        pass

    # Final fallback: Rule-based AI (works offline, 100% free)
    return rule_based_ai(message, interaction_type, known_contact, contact_name)


def parse_json_response(content):
    """Parse JSON from AI response, handling markdown code blocks"""
    if not content:
        return None

    content = content.strip()

    # Handle markdown code blocks
    if "```json" in content:
        content = content.split("```json")[1].split("```")[0]
    elif "```" in content:
        content = content.split("```")[1].split("```")[0]

    # Find JSON object
    if not content.startswith("{"):
        start = content.find("{")
        end = content.rfind("}")
        if start != -1 and end != -1:
            content = content[start : end + 1]

    try:
        return json.loads(content)
    except json.JSONDecodeError:
        return None


def rule_based_ai(message, interaction_type, known_contact, contact_name):
    """100% free offline rule-based AI - works without any external service"""

    message_lower = message.lower()

    emergency_keywords = [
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
    ]
    spam_keywords = [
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
        "prize",
    ]

    is_emergency = any(kw in message_lower for kw in emergency_keywords)
    is_spam = any(kw in message_lower for kw in spam_keywords)

    # Determine classification and action
    if is_spam:
        classification = "spam"
        action = "block"
        reply = ""
    elif is_emergency:
        classification = "urgent"
        action = "take_message"
        reply = "This has been marked urgent and saved for immediate review."
    elif "?" in message:
        classification = "normal"
        action = "continue"
        reply = "I will pass your question to Mohammed."
    elif interaction_type == "call":
        classification = "normal"
        action = "take_message"
        reply = "Please leave your message and I will save it."
    else:
        classification = "normal"
        action = "end"
        reply = "Thank you. Your message has been saved."

    # Personalize for known contacts
    if known_contact and contact_name:
        if reply:
            reply = f"Hello {contact_name}. {reply}"
        else:
            reply = f"Goodbye {contact_name}."

    return {
        "reply": reply,
        "action": action,
        "summary": message[:120] if len(message) > 120 else message,
        "classification": classification,
        "is_emergency": is_emergency,
        "is_spam": is_spam,
        "caller_intent": detect_intent(message_lower),
        "should_block": is_spam,
        "provider": "rule_based_fallback",
    }


def detect_intent(message_lower):
    """Detect caller intent from message"""
    if any(k in message_lower for k in ["emergency", "help", "urgent"]):
        return "emergency"
    if any(k in message_lower for k in ["win", "free", "lottery"]):
        return "spam"
    if "appointment" in message_lower:
        return "appointment"
    if "call back" in message_lower or "return call" in message_lower:
        return "call_back"
    if "message" in message_lower or "tell" in message_lower:
        return "leave_message"
    if "question" in message_lower or "?" in message_lower:
        return "question"
    if "sales" in message_lower or "sell" in message_lower:
        return "sales"
    return "general_inquiry"
