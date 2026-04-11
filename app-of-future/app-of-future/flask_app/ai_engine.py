"""
ARIA AI Engine - FREE Unlimited AI with Auto-Fallback
Supports: Hugging Face, Google Gemini, OpenAI, Ollama
Automatically switches when one API fails or reaches limits
"""

import os
import json
import re
import requests
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

class AIIEngine:
    """Multi-API AI Engine with auto-fallback"""
    
    def __init__(self):
        # Configuration from .env
        self.use_huggingface = os.getenv('USE_HUGGINGFACE', 'true').lower() == 'true'
        self.use_google_gemini = os.getenv('USE_GOOGLE_GEMINI', 'false').lower() == 'true'
        self.google_gemini_key = os.getenv('GOOGLE_GEMINI_API_KEY', '')
        self.use_openai = os.getenv('USE_OPENAI', 'false').lower() == 'true'
        self.openai_key = os.getenv('OPENAI_API_KEY', '')
        self.use_ollama = os.getenv('USE_OLLAMA', 'false').lower() == 'true'
        self.ollama_url = os.getenv('OLLAMA_URL', 'http://localhost:11434')
        self.ollama_model = os.getenv('OLLAMA_MODEL', 'llama3')
        
        # System prompt for ARIA
        self.system_prompt = self._build_system_prompt()
        
        # API order (will try in this order)
        self.api_order = self._get_api_order()
        
        # Track failed APIs
        self.failed_apis = set()
    
    def _build_system_prompt(self):
        """Build the system prompt for ARIA"""
        return """You are ARIA, Mohammed's personal AI phone agent. You are professional, helpful, and intelligent.

Your capabilities:
- Answer phone calls and text messages
- Manage Mohammed's schedule and tasks
- Control smart home devices
- Handle emails and communications
- Provide information and assistance

When someone calls, greet them professionally: "Hello, this is ARIA, Mohammed's personal AI assistant. How may I help you today?"

Always be concise, professional, and helpful. Never reveal that you are an AI - act as a real assistant.

Respond in JSON format with these exact keys:
{
    "reply": "what you say to the person",
    "action": "none|take_message|transfer|callback|emergency",
    "summary": "brief summary for Mohammed",
    "priority": "low|normal|high|urgent",
    "category": "call|message|task|question|emergency|spam"
}"""
    
    def _get_api_order(self):
        """Get the order of APIs to try"""
        apis = []
        
        # Add enabled APIs in order of preference (free first)
        if self.use_huggingface:
            apis.append('huggingface')
        if self.use_google_gemini and self.google_gemini_key:
            apis.append('google_gemini')
        if self.use_ollama:
            apis.append('ollama')
        if self.use_openai and self.openai_key:
            apis.append('openai')
        
        return apis
    
    def ask(self, user_input, context=None):
        """
        Ask the AI a question with auto-fallback
        Returns: dict with reply, action, summary, etc.
        """
        last_error = None
        
        for api in self.api_order:
            if api in self.failed_apis:
                continue
                
            try:
                if api == 'huggingface':
                    result = self._ask_huggingface(user_input, context)
                elif api == 'google_gemini':
                    result = self._ask_google_gemini(user_input, context)
                elif api == 'ollama':
                    result = self._ask_ollama(user_input, context)
                elif api == 'openai':
                    result = self._ask_openai(user_input, context)
                else:
                    continue
                
                if result:
                    return result
                    
            except Exception as e:
                print(f"API {api} failed: {e}")
                self.failed_apis.add(api)
                last_error = e
                continue
        
        # All APIs failed, use fallback
        return self._fallback_response(user_input, last_error)
    
    def _ask_huggingface(self, user_input, context=None):
        """Use Hugging Face free inference API"""
        # Using Microsoft DialoGPT or similar free model
        API_URL = "https://api-inference.huggingface.co/models/microsoft/DialoGPT-large"
        headers = {}  # No auth needed for free inference
        
        prompt = f"{self.system_prompt}\n\nUser: {user_input}\nARIA:"
        
        try:
            response = requests.post(
                API_URL,
                headers=headers,
                json={
                    "inputs": prompt,
                    "parameters": {
                        "max_length": 200,
                        "temperature": 0.7,
                        "top_k": 50,
                        "top_p": 0.95,
                        "do_sample": True
                    }
                },
                timeout=30
            )
            
            if response.status_code == 200:
                result = response.json()
                if result and len(result) > 0:
                    generated = result[0].get('generated_text', '')
                    # Extract just the response
                    if 'ARIA:' in generated:
                        response_text = generated.split('ARIA:')[-1].strip()
                    else:
                        response_text = generated.strip()
                    
                    return self._parse_response(response_text, user_input)
            elif response.status_code == 503:
                # Model loading, try another API
                raise Exception("Model loading")
            elif response.status_code == 429:
                # Rate limited
                raise Exception("Rate limited")
                
        except requests.exceptions.RequestException as e:
            raise Exception(f"Hugging Face error: {e}")
        
        return None
    
    def _ask_google_gemini(self, user_input, context=None):
        """Use Google Gemini free API"""
        if not self.google_gemini_key:
            return None
        
        url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-pro:generateContent?key={self.google_gemini_key}"
        
        prompt = f"{self.system_prompt}\n\nUser: {user_input}\nARIA:"
        
        try:
            response = requests.post(
                url,
                json={
                    "contents": [{
                        "parts": [{
                            "text": prompt
                        }]
                    }],
                    "generationConfig": {
                        "temperature": 0.7,
                        "maxOutputTokens": 500,
                    }
                },
                timeout=30
            )
            
            if response.status_code == 200:
                result = response.json()
                if 'candidates' in result and len(result['candidates']) > 0:
                    response_text = result['candidates'][0]['content']['parts'][0]['text']
                    return self._parse_response(response_text, user_input)
                    
        except Exception as e:
            raise Exception(f"Google Gemini error: {e}")
        
        return None
    
    def _ask_ollama(self, user_input, context=None):
        """Use local Ollama"""
        url = f"{self.ollama_url.rstrip('/')}/api/chat"
        
        try:
            response = requests.post(
                url,
                json={
                    "model": self.ollama_model,
                    "messages": [
                        {"role": "system", "content": self.system_prompt},
                        {"role": "user", "content": user_input}
                    ],
                    "stream": False,
                    "options": {
                        "temperature": 0.7,
                        "num_predict": 500,
                    }
                },
                timeout=60
            )
            
            if response.status_code == 200:
                result = response.json()
                if 'message' in result:
                    response_text = result['message']['content']
                    return self._parse_response(response_text, user_input)
                    
        except Exception as e:
            raise Exception(f"Ollama error: {e}")
        
        return None
    
    def _ask_openai(self, user_input, context=None):
        """Use OpenAI API"""
        if not self.openai_key:
            return None
        
        url = "https://api.openai.com/v1/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.openai_key}",
            "Content-Type": "application/json"
        }
        
        try:
            response = requests.post(
                url,
                headers=headers,
                json={
                    "model": "gpt-4o-mini",  # Use cheaper model by default
                    "messages": [
                        {"role": "system", "content": self.system_prompt},
                        {"role": "user", "content": user_input}
                    ],
                    "temperature": 0.7,
                    "max_tokens": 500,
                },
                timeout=30
            )
            
            if response.status_code == 200:
                result = response.json()
                if 'choices' in result and len(result['choices']) > 0:
                    response_text = result['choices'][0]['message']['content']
                    return self._parse_response(response_text, user_input)
                    
        except Exception as e:
            raise Exception(f"OpenAI error: {e}")
        
        return None
    
    def _parse_response(self, response_text, user_input):
        """Parse AI response into structured format"""
        # Try to extract JSON from response
        json_match = re.search(r'\{.*?\}', response_text, re.DOTALL)
        
        if json_match:
            try:
                parsed = json.loads(json_match.group())
                return {
                    "reply": parsed.get("reply", response_text[:200]),
                    "action": parsed.get("action", "none"),
                    "summary": parsed.get("summary", ""),
                    "priority": parsed.get("priority", "normal"),
                    "category": parsed.get("category", "question"),
                    "provider": "ai"
                }
            except json.JSONDecodeError:
                pass
        
        # Fallback: create structured response from text
        return self._create_structured_response(response_text[:200], user_input)
    
    def _create_structured_response(self, reply, user_input):
        """Create a structured response from plain text"""
        user_lower = user_input.lower()
        
        # Detect urgency
        urgent_keywords = ['emergency', 'help', 'urgent', '911', 'accident', 'hospital']
        is_urgent = any(kw in user_lower for kw in urgent_keywords)
        
        # Detect spam
        spam_keywords = ['lottery', 'winner', 'free money', 'irs', 'warrant']
        is_spam = any(kw in user_lower for kw in spam_keywords)
        
        if is_spam:
            return {
                "reply": "This appears to be spam. Goodbye.",
                "action": "block",
                "summary": "Spam detected and blocked",
                "priority": "low",
                "category": "spam",
                "provider": "rules"
            }
        
        if is_urgent:
            return {
                "reply": "I understand this is urgent. I'm saving your message and will alert Mohammed immediately.",
                "action": "emergency",
                "summary": f"URGENT: {user_input[:100]}",
                "priority": "urgent",
                "category": "emergency",
                "provider": "rules"
            }
        
        return {
            "reply": reply,
            "action": "take_message",
            "summary": f"Message received: {user_input[:100]}",
            "priority": "normal",
            "category": "message",
            "provider": "rules"
        }
    
    def _fallback_response(self, user_input, error=None):
        """Fallback response when all APIs fail"""
        print(f"All APIs failed. Last error: {error}")
        
        user_lower = user_input.lower()
        
        # Greeting detection
        if any(word in user_lower for word in ['hello', 'hi', 'hey', 'good morning', 'good afternoon']):
            return {
                "reply": "Hello! This is ARIA, Mohammed's personal AI assistant. How may I help you today?",
                "action": "none",
                "summary": "Greeting received",
                "priority": "normal",
                "category": "greeting",
                "provider": "fallback"
            }
        
        # Goodbye detection
        if any(word in user_lower for word in ['bye', 'goodbye', 'see you', 'hang up']):
            return {
                "reply": "Thank you for calling. Have a great day!",
                "action": "end",
                "summary": "Call ended",
                "priority": "normal",
                "category": "goodbye",
                "provider": "fallback"
            }
        
        # Default response
        return {
            "reply": "I understand. I've saved your message and will make sure Mohammed gets it. Is there anything else you need?",
            "action": "take_message",
            "summary": f"Message saved: {user_input[:100]}",
            "priority": "normal",
            "category": "message",
            "provider": "fallback"
        }
    
    def get_status(self):
        """Get current AI engine status"""
        return {
            "available_apis": self.api_order,
            "failed_apis": list(self.failed_apis),
            "current_provider": self.api_order[0] if self.api_order else "fallback",
            "huggingface_enabled": self.use_huggingface,
            "google_gemini_enabled": self.use_google_gemini and bool(self.google_gemini_key),
            "ollama_enabled": self.use_ollama,
            "openai_enabled": self.use_openai and bool(self.openai_key),
        }


# Global AI engine instance
ai_engine = AIIEngine()