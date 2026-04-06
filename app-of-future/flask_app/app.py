from flask import Flask, request, jsonify, render_template
from flask_cors import CORS
import os
from dotenv import load_dotenv
import json
import requests

# Load environment variables
load_dotenv()

app = Flask(__name__)
CORS(app)

# Use LM Studio (free local AI with Qwen 9B)
LM_STUDIO_URL = os.getenv("LM_STUDIO_URL", "http://localhost:1234/v1/chat/completions")
LM_STUDIO_MODEL = os.getenv("LM_STUDIO_MODEL", "qwen2.5")

# Legacy Ollama config (alternative)
OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3")
openai_api_key = os.getenv("OPENAI_API_KEY", "")

# Global state
current_mode = "PHONE_MODE"


def get_aria_response(user_input):
    """Get response from Ollama or OpenAI"""
    system_prompt = f"""You are ARIA, Mohammed's AI phone assistant. You help manage calls, messages, and phone tasks.
Current mode: {current_mode}

Respond in JSON format with:
{{
    "spoken_reply": "what you say to user",
    "action": "None/Send SMS/Open App/Make Call/Set Reminder",
    "mode": "{current_mode}",
    "details": {{}}
}}

Rules:
- Always respond in JSON
- Keep responses short
- Respect privacy"""


@app.route("/")
def index():
    """Serve the main HTML interface"""
    return render_template("index.html")


@app.route("/api/data", methods=["GET"])
def get_data():
    """API endpoint for frontend to test connection"""
    return jsonify(
        {
            "message": "Hello from the Flask Backend!",
            "status": "connected",
            "mode": current_mode,
        }
    )


@app.route("/ask", methods=["POST"])
def ask():
    """Main endpoint for ARIA interaction"""
    try:
        # Get user input from request
        user_input = request.json.get("message", "")

        if not user_input:
            return jsonify({"error": "No message provided"}), 400

        # Get AI response
        ai_response = get_aria_response(user_input)

        # Execute action if needed
        if ai_response.get("action") != "None":
            execute_command(ai_response["action"])

        return jsonify({"success": True, "response": ai_response})

    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


def get_aria_response(user_input):
    """Get response from Ollama or OpenAI"""
    system_prompt = f"""You are ARIA, Mohammed's AI phone assistant. You help manage calls, messages, and phone tasks.
Current mode: {current_mode}

Respond in JSON format with:
{{
    "spoken_reply": "what you say to user",
    "action": "None/Send SMS/Open App/Make Call/Set Reminder",
    "mode": "{current_mode}",
    "details": {{}}
}}

Rules:
- Always respond in JSON
- Keep responses short
- Respect privacy"""

    try:
        # Try LM Studio first (free local AI)
        if LM_STUDIO_URL:
            try:
                response = requests.post(
                    LM_STUDIO_URL,
                    json={
                        "model": LM_STUDIO_MODEL,
                        "messages": [
                            {"role": "system", "content": system_prompt},
                            {"role": "user", "content": user_input},
                        ],
                        "temperature": 0.7,
                        "max_tokens": 500,
                    },
                    timeout=60,
                )
                if response.status_code == 200:
                    content = response.json()["choices"][0]["message"]["content"]
                    try:
                        return json.loads(content)
                    except:
                        return {
                            "spoken_reply": content[:200]
                            if len(content) > 200
                            else content,
                            "action": "None",
                            "mode": current_mode,
                            "details": {},
                        }
            except Exception as lm_err:
                print(f"LM Studio error: {lm_err}")

        # Try Ollama (free)
        if OLLAMA_URL:
            try:
                response = requests.post(
                    f"{OLLAMA_URL}/api/chat",
                    json={
                        "model": OLLAMA_MODEL,
                        "messages": [
                            {"role": "system", "content": system_prompt},
                            {"role": "user", "content": user_input},
                        ],
                        "stream": False,
                    },
                    timeout=30,
                )
                if response.status_code == 200:
                    content = response.json()["message"]["content"]
                    try:
                        return json.loads(content)
                    except:
                        return {
                            "spoken_reply": content[:200]
                            if len(content) > 200
                            else content,
                            "action": "None",
                            "mode": current_mode,
                            "details": {},
                        }
            except Exception as ollama_err:
                print(f"Ollama error: {ollama_err}")

        # Fallback to OpenAI if configured
        if openai_api_key and openai_api_key != "your_openai_api_key_here":
            import openai

            openai.api_key = openai_api_key
            response = openai.ChatCompletion.create(
                model="gpt-4o",
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_input},
                ],
                max_tokens=500,
                temperature=0.7,
            )
            ai_text = response.choices[0].message.content
            return json.loads(ai_text)

        # No AI configured
        return {
            "spoken_reply": "AI not configured. Please set up Ollama or add OpenAI API key.",
            "action": "None",
            "mode": current_mode,
            "details": {},
        }
    except Exception as e:
        return {
            "spoken_reply": "Sorry, I'm having trouble processing your request.",
            "action": "None",
            "mode": current_mode,
            "details": {},
        }
        ai_response = json.loads(ai_text)

        # Update global mode if changed
        global current_mode
        if ai_response.get("mode") and ai_response["mode"] != current_mode:
            current_mode = ai_response["mode"]

        return ai_response

    except json.JSONDecodeError:
        # Fallback if AI doesn't return valid JSON
        return {
            "spoken_reply": "I understand. How can I help you further?",
            "action": "None",
            "mode": current_mode,
        }
    except Exception as e:
        return {
            "spoken_reply": "Sorry, I'm having trouble processing your request right now.",
            "action": "None",
            "mode": current_mode,
        }


def execute_command(action):
    """Placeholder function to execute commands"""
    print(f"ARIA: Executing command - {action}")
    # TODO: Implement actual command execution
    # This will eventually connect to phone automation (Tasker/Shortcuts)


if __name__ == "__main__":
    # Check for required environment variables
    required_vars = ["OPENAI_API_KEY"]
    missing_vars = [var for var in required_vars if not os.getenv(var)]

    if missing_vars:
        print(f"Warning: Missing environment variables: {', '.join(missing_vars)}")
        print("Please check your .env file.")

    print(f"ARIA Server starting on http://localhost:3000")
    print(f"Current mode: {current_mode}")

    app.run(debug=True, host="0.0.0.0", port=5000)
