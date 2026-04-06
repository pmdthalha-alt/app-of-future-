from flask import Flask, request, jsonify, render_template
import openai
import os
import requests
import json
from dotenv import load_dotenv
from datetime import datetime

# Load environment variables
load_dotenv()

app = Flask(__name__)

# Initialize OpenAI client
openai.api_key = os.getenv('OPENAI_API_KEY')

# Configuration
ELEVENLABS_API_KEY = os.getenv('ELEVENLABS_API_KEY')
ELEVENLABS_VOICE_ID = os.getenv('ELEVENLABS_VOICE_ID', 'default_voice_id')
TWILIO_ACCOUNT_SID = os.getenv('TWILIO_ACCOUNT_SID')
TWILIO_AUTH_TOKEN = os.getenv('TWILIO_AUTH_TOKEN')
WEBHOOK_URL = os.getenv('WEBHOOK_URL', 'http://localhost:5000/webhook')

# Global state
current_mode = "PHONE_MODE"

@app.route('/')
def index():
    """Render the main dashboard interface"""
    return render_template('index.html', mode=current_mode)

@app.route('/api/chat', methods=['POST'])
def chat():
    """Handle text input and send to OpenAI"""
    try:
        user_input = request.json.get('message', '')
        
        # Get AI response
        ai_response = get_aria_response(user_input)
        
        # Execute action if needed
        if ai_response.get('action') != 'None':
            execute_action(ai_response['action'], ai_response.get('details', {}))
        
        return jsonify({
            'success': True,
            'response': ai_response
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/voice', methods=['POST'])
def voice():
    """Handle incoming calls from Twilio"""
    try:
        # This is a TwiML response for handling voice calls
        from twilio.twiml.voice_response import VoiceResponse, Gather, Say, Record
        
        response = VoiceResponse()
        
        # Greet the caller
        greeting = Say("Hello! You've reached Mohammed's phone. ARIA is here to help. Please state your message.")
        response.append(greeting)
        
        # Gather speech input
        gather = Gather(input='speech', action='/process_speech', method='POST', timeout=5)
        gather.say("Please speak your message now.")
        response.append(gather)
        
        # If no speech detected, record audio
        response.record(
            action='/process_recording',
            method='POST',
            timeout=10,
            finish_on_key='#'
        )
        
        return str(response)
        
    except Exception as e:
        return str(VoiceResponse().say("Sorry, there was an error processing your call."))

@app.route('/process_speech', methods=['POST'])
def process_speech():
    """Process speech input from Twilio"""
    try:
        from twilio.twiml.voice_response import VoiceResponse, Say
        
        # Get the speech result
        speech_result = request.form.get('SpeechResult', '')
        
        if speech_result:
            # Send to ARIA's brain
            ai_response = get_aria_response(speech_result)
            
            # Convert response to speech using ElevenLabs
            audio_url = text_to_speech(ai_response['spoken_reply'])
            
            # Respond to caller
            response = VoiceResponse()
            response.play(audio_url)
        else:
            response = VoiceResponse()
            response.say("I didn't catch that. Please try again.")
        
        return str(response)
        
    except Exception as e:
        return str(VoiceResponse().say("Sorry, there was an error processing your message."))

@app.route('/process_recording', methods=['POST'])
def process_recording():
    """Process recorded audio using Whisper"""
    try:
        from twilio.twiml.voice_response import VoiceResponse, Say
        
        # Get the recording URL
        recording_url = request.form.get('RecordingUrl', '')
        
        if recording_url:
            # Download and transcribe the recording
            transcription = transcribe_audio(recording_url)
            
            if transcription:
                # Send to ARIA's brain
                ai_response = get_aria_response(transcription)
                
                # Convert response to speech
                audio_url = text_to_speech(ai_response['spoken_reply'])
                
                # Respond to caller
                response = VoiceResponse()
                response.play(audio_url)
            else:
                response = VoiceResponse()
                response.say("I couldn't understand the recording. Please try again.")
        else:
            response = VoiceResponse()
            response.say("No recording found.")
        
        return str(response)
        
    except Exception as e:
        return str(VoiceResponse().say("Sorry, there was an error processing your recording."))

@app.route('/webhook', methods=['POST'])
def webhook():
    """Handle webhook responses from phone automation"""
    try:
        data = request.json
        print(f"Webhook received: {data}")
        
        return jsonify({'success': True, 'message': 'Webhook processed'})
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

def get_aria_response(user_input):
    """Send input to OpenAI and get structured response"""
    try:
        # System prompt defining ARIA's personality and capabilities
        system_prompt = """You are ARIA (Adaptive Remote Intelligence Agent), Mohammed's personal phone agent. 
        You are not a chatbot - you are the operating layer of his device. 
        You must respond with a JSON object containing exactly these fields:
        {
            "spoken_reply": "Your response to say to the user",
            "action": "The action to take (e.g., 'Send text', 'Set reminder', 'Open app', 'None')",
            "mode": "Current system mode (PHONE_MODE or AGENT_MODE)",
            "details": {
                "target": "Who/what the action is for",
                "content": "The content of the action"
            }
        }
        
        Current mode: {mode}
        
        Rules:
        - Always respond in JSON format only
        - Never add explanations outside the JSON
        - Keep responses concise and actionable
        - Respect privacy - never access banking or share location without confirmation
        - Classify messages: urgent (family/emergency), personal (friends), spam (promos), promo (ads)
        """.format(mode=current_mode)
        
        response = openai.ChatCompletion.create(
            model="gpt-4o",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_input}
            ],
            max_tokens=500,
            temperature=0.7
        )
        
        # Parse the JSON response
        ai_text = response.choices[0].message.content
        ai_response = json.loads(ai_text)
        
        # Update global mode if changed
        global current_mode
        if ai_response.get('mode') and ai_response['mode'] != current_mode:
            current_mode = ai_response['mode']
        
        return ai_response
        
    except json.JSONDecodeError:
        # Fallback if AI doesn't return valid JSON
        return {
            "spoken_reply": "I understand. How can I help you further?",
            "action": "None",
            "mode": current_mode,
            "details": {}
        }
    except Exception as e:
        return {
            "spoken_reply": "Sorry, I'm having trouble processing your request right now.",
            "action": "None", 
            "mode": current_mode,
            "details": {}
        }

def text_to_speech(text):
    """Convert text to speech using ElevenLabs API"""
    try:
        url = f"https://api.elevenlabs.io/v1/text-to-speech/{ELEVENLABS_VOICE_ID}"
        
        headers = {
            "xi-api-key": ELEVENLABS_API_KEY,
            "Content-Type": "application/json"
        }
        
        data = {
            "text": text,
            "model_id": "eleven_monolingual_v1",
            "voice_settings": {
                "stability": 0.75,
                "similarity_boost": 0.75
            }
        }
        
        response = requests.post(url, headers=headers, json=data)
        response.raise_for_status()
        
        # Save audio file
        audio_filename = f"static/audio/response_{datetime.now().strftime('%Y%m%d_%H%M%S')}.mp3"
        with open(audio_filename, 'wb') as f:
            f.write(response.content)
        
        return f"/{audio_filename}"
        
    except Exception as e:
        print(f"Text-to-speech error: {e}")
        return None

def transcribe_audio(audio_url):
    """Transcribe audio using OpenAI Whisper"""
    try:
        # Download the audio file
        response = requests.get(audio_url)
        response.raise_for_status()
        
        # Save temporary audio file
        temp_filename = "temp_audio.wav"
        with open(temp_filename, 'wb') as f:
            f.write(response.content)
        
        # Transcribe using Whisper
        with open(temp_filename, 'rb') as audio_file:
            transcript = openai.Audio.transcribe(
                model="whisper-1",
                file=audio_file
            )
        
        # Clean up temp file
        os.remove(temp_filename)
        
        return transcript['text']
        
    except Exception as e:
        print(f"Transcription error: {e}")
        return None

def execute_action(action, details):
    """Execute actions by sending to webhook"""
    try:
        if action == "None" or not action:
            return
            
        payload = {
            "action": action,
            "details": details,
            "timestamp": datetime.now().isoformat(),
            "mode": current_mode
        }
        
        response = requests.post(WEBHOOK_URL, json=payload)
        response.raise_for_status()
        
        print(f"Action executed: {action} - {details}")
        
    except Exception as e:
        print(f"Action execution error: {e}")

if __name__ == '__main__':
    # Check for required environment variables
    required_vars = ['OPENAI_API_KEY', 'ELEVENLABS_API_KEY', 'TWILIO_ACCOUNT_SID', 'TWILIO_AUTH_TOKEN']
    missing_vars = [var for var in required_vars if not os.getenv(var)]
    
    if missing_vars:
        print(f"Warning: Missing environment variables: {', '.join(missing_vars)}")
        print("Please check your .env file.")
    
    app.run(debug=True, host='0.0.0.0', port=5000)