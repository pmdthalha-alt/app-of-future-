#!/usr/bin/env python3
"""
App Interface - Web-based interface using Flask
"""

from typing import Optional, Dict, Any
import json
import threading
from pathlib import Path
from utils.logger import get_logger


class AppInterface:
    """Web-based interface for the AI system using Flask"""
    
    def __init__(self, brain, config: Dict[str, Any]):
        """
        Initialize App Interface
        
        Args:
            brain: Brain instance for processing
            config: Configuration dictionary
        """
        self.brain = brain
        self.config = config
        self.logger = get_logger()
        
        # Server settings
        self.host = config.get("interface", {}).get("host", "0.0.0.0")
        self.port = config.get("interface", {}).get("app_port", 8080)
        
        # Flask app (lazy loaded)
        self.app = None
        self._setup_flask()
        
        self.logger.info(f"App Interface initialized on port {self.port}")
    
    def _setup_flask(self):
        """Setup Flask application"""
        try:
            from flask import Flask, request, jsonify, render_template_string
            
            self.app = Flask(__name__)
            self.request = request
            self.jsonify = jsonify
            self.render_template_string = render_template_string
            
            # Setup routes
            self._setup_routes()
            
        except ImportError:
            self.logger.warning("Flask not installed. Install with: pip install flask")
            self.logger.info("App interface will not be available")
    
    def _setup_routes(self):
        """Setup Flask routes"""
        
        @self.app.route('/')
        def index():
            """Main page"""
            return self.render_template_string(self._get_html_template())
        
        @self.app.route('/api/chat', methods=['POST'])
        def chat():
            """Chat API endpoint"""
            data = self.request.get_json()
            
            if not data or 'message' not in data:
                return self.jsonify({'error': 'No message provided'}), 400
            
            message = data['message']
            
            try:
                response = self.brain.process(message)
                
                return self.jsonify({
                    'success': True,
                    'response': response,
                    'message': message
                })
                
            except Exception as e:
                self.logger.error(f"Error processing message: {e}")
                return self.jsonify({
                    'success': False,
                    'error': str(e)
                }), 500
        
        @self.app.route('/api/status', methods=['GET'])
        def status():
            """Get system status"""
            model_info = self.brain.model.get_model_info() if hasattr(self.brain, 'model') else {}
            memory_stats = self.brain.memory.get_stats() if hasattr(self.brain, 'memory') else {}
            
            return self.jsonify({
                'status': 'running',
                'model': model_info,
                'memory': memory_stats
            })
        
        @self.app.route('/api/memory', methods=['GET'])
        def get_memory():
            """Get memory statistics"""
            stats = self.brain.memory.get_stats()
            return self.jsonify(stats)
        
        @self.app.route('/api/memory/search', methods=['POST'])
        def search_memory():
            """Search memory"""
            data = self.request.get_json()
            
            if not data or 'query' not in data:
                return self.jsonify({'error': 'No query provided'}), 400
            
            query = data['query']
            results = self.brain.memory.search_memory(query)
            
            return self.jsonify({
                'query': query,
                'results': results[:10]  # Limit results
            })
        
        @self.app.route('/api/conversations', methods=['GET'])
        def get_conversations():
            """Get recent conversations"""
            limit = self.request.args.get('limit', 10, type=int)
            conversations = self.brain.memory.get_recent_conversations(limit)
            
            return self.jsonify({
                'conversations': conversations
            })
        
        @self.app.route('/api/voice/speak', methods=['POST'])
        def voice_speak():
            """Text-to-speech endpoint"""
            data = self.request.get_json()
            
            if not data or 'text' not in data:
                return self.jsonify({'error': 'No text provided'}), 400
            
            text = data['text']
            
            # Try to use voice output if available
            try:
                from output.voice_output import VoiceOutput
                voice = VoiceOutput(self.config.get("voice", {}))
                
                if voice.initialize():
                    voice.speak(text)
                    return self.jsonify({'success': True})
                else:
                    return self.jsonify({'success': False, 'error': 'Voice not available'}), 500
            except Exception as e:
                return self.jsonify({'success': False, 'error': str(e)}), 500
        
        @self.app.route('/api/voice/listen', methods=['POST'])
        def voice_listen():
            """Speech-to-text endpoint"""
            try:
                from voice.speech_to_text import SpeechToText
                stt = SpeechToText(self.config.get("voice", {}))
                
                if stt.initialize():
                    text = stt.transcribe_microphone()
                    return self.jsonify({'text': text})
                else:
                    return self.jsonify({'error': 'STT not available'}), 500
            except Exception as e:
                return self.jsonify({'success': False, 'error': str(e)}), 500
        
        @self.app.route('/api/personality', methods=['GET'])
        def get_personality():
            """Get current personality info"""
            personality = self.brain.personality
            
            return self.jsonify({
                'traits': personality.personality_traits,
                'rules': [r.get('text', str(r)) for r in personality.rules]
            })
    
    def _get_html_template(self) -> str:
        """Get HTML template for the web interface"""
        return '''
        <!DOCTYPE html>
        <html lang="en">
        <head>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <title>AI System</title>
            <style>
                * { margin: 0; padding: 0; box-sizing: border-box; }
                body {
                    font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
                    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                    min-height: 100vh;
                    display: flex;
                    justify-content: center;
                    align-items: center;
                    padding: 20px;
                }
                .container {
                    background: white;
                    border-radius: 20px;
                    box-shadow: 0 20px 60px rgba(0,0,0,0.3);
                    width: 100%;
                    max-width: 600px;
                    max-height: 80vh;
                    display: flex;
                    flex-direction: column;
                    overflow: hidden;
                }
                .header {
                    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                    color: white;
                    padding: 20px;
                    text-align: center;
                }
                .header h1 { font-size: 24px; margin-bottom: 5px; }
                .header p { opacity: 0.8; font-size: 14px; }
                .messages {
                    flex: 1;
                    overflow-y: auto;
                    padding: 20px;
                    display: flex;
                    flex-direction: column;
                    gap: 15px;
                }
                .message {
                    max-width: 80%;
                    padding: 12px 16px;
                    border-radius: 18px;
                    line-height: 1.5;
                }
                .message.user {
                    align-self: flex-end;
                    background: #667eea;
                    color: white;
                    border-bottom-right-radius: 4px;
                }
                .message.ai {
                    align-self: flex-start;
                    background: #f0f0f0;
                    color: #333;
                    border-bottom-left-radius: 4px;
                }
                .input-area {
                    padding: 20px;
                    background: #f8f9fa;
                    display: flex;
                    gap: 10px;
                }
                .input-area input {
                    flex: 1;
                    padding: 12px 20px;
                    border: 2px solid #e0e0e0;
                    border-radius: 25px;
                    font-size: 16px;
                    outline: none;
                    transition: border-color 0.3s;
                }
                .input-area input:focus {
                    border-color: #667eea;
                }
                .input-area button {
                    padding: 12px 24px;
                    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                    color: white;
                    border: none;
                    border-radius: 25px;
                    font-size: 16px;
                    cursor: pointer;
                    transition: transform 0.2s;
                }
                .input-area button:hover {
                    transform: scale(1.05);
                }
                .input-area button:disabled {
                    opacity: 0.6;
                    cursor: not-allowed;
                }
                .status {
                    padding: 8px 20px;
                    background: #f8f9fa;
                    text-align: center;
                    font-size: 12px;
                    color: #666;
                    border-top: 1px solid #e0e0e0;
                }
                .typing-indicator {
                    display: none;
                    padding: 12px 16px;
                    background: #f0f0f0;
                    border-radius: 18px;
                    border-bottom-left-radius: 4px;
                    align-self: flex-start;
                }
                .typing-indicator span {
                    display: inline-block;
                    width: 8px;
                    height: 8px;
                    background: #999;
                    border-radius: 50%;
                    margin: 0 2px;
                    animation: bounce 1.4s infinite ease-in-out both;
                }
                .typing-indicator span:nth-child(1) { animation-delay: -0.32s; }
                .typing-indicator span:nth-child(2) { animation-delay: -0.16s; }
                @keyframes bounce {
                    0%, 80%, 100% { transform: scale(0); }
                    40% { transform: scale(1); }
                }
            </style>
        </head>
        <body>
            <div class="container">
                <div class="header">
                    <h1>🤖 AI System</h1>
                    <p>Your local AI assistant</p>
                </div>
                <div class="messages" id="messages">
                    <div class="message ai">Hey! I'm your AI assistant. What's up? 😊</div>
                </div>
                <div class="typing-indicator" id="typing">
                    <span></span><span></span><span></span>
                </div>
                <div class="input-area">
                    <input type="text" id="userInput" placeholder="Type your message..." autofocus>
                    <button id="sendBtn" onclick="sendMessage()">Send</button>
                </div>
                <div class="status" id="status">Connected</div>
            </div>
            
            <script>
                const messagesDiv = document.getElementById('messages');
                const userInput = document.getElementById('userInput');
                const sendBtn = document.getElementById('sendBtn');
                const typingDiv = document.getElementById('typing');
                const statusDiv = document.getElementById('status');
                
                userInput.addEventListener('keypress', (e) => {
                    if (e.key === 'Enter') sendMessage();
                });
                
                async function sendMessage() {
                    const message = userInput.value.trim();
                    if (!message) return;
                    
                    // Add user message
                    addMessage(message, 'user');
                    userInput.value = '';
                    sendBtn.disabled = true;
                    typingDiv.style.display = 'block';
                    messagesDiv.scrollTop = messagesDiv.scrollHeight;
                    
                    try {
                        const response = await fetch('/api/chat', {
                            method: 'POST',
                            headers: { 'Content-Type': 'application/json' },
                            body: JSON.stringify({ message })
                        });
                        
                        const data = await response.json();
                        
                        typingDiv.style.display = 'none';
                        sendBtn.disabled = false;
                        
                        if (data.success && data.response) {
                            addMessage(data.response, 'ai');
                        } else {
                            addMessage('Sorry, I had trouble processing that.', 'ai');
                        }
                    } catch (error) {
                        typingDiv.style.display = 'none';
                        sendBtn.disabled = false;
                        addMessage('Error connecting to server.', 'ai');
                        console.error('Error:', error);
                    }
                    
                    messagesDiv.scrollTop = messagesDiv.scrollHeight;
                }
                
                function addMessage(text, type) {
                    const div = document.createElement('div');
                    div.className = `message ${type}`;
                    div.textContent = text;
                    messagesDiv.appendChild(div);
                    messagesDiv.scrollTop = messagesDiv.scrollHeight;
                }
                
                // Update status
                async function checkStatus() {
                    try {
                        const response = await fetch('/api/status');
                        const data = await response.json();
                        statusDiv.textContent = data.status === 'running' ? 'Connected' : 'Disconnected';
                    } catch (error) {
                        statusDiv.textContent = 'Disconnected';
                    }
                }
                
                setInterval(checkStatus, 5000);
            </script>
        </body>
        </html>
        '''
    
    def run(self):
        """Run the app interface"""
        if self.app is None:
            self.logger.error("Flask not available, cannot start app interface")
            return
        
        self.logger.info(f"Starting web server on {self.host}:{self.port}")
        print(f"\n🌐 Web interface available at: http://localhost:{self.port}")
        print("Press Ctrl+C to stop\n")
        
        try:
            self.app.run(host=self.host, port=self.port, debug=False, threaded=True)
        except Exception as e:
            self.logger.error(f"Error starting web server: {e}")
    
    def run_in_background(self):
        """Run the app interface in a background thread"""
        thread = threading.Thread(target=self.run, daemon=True)
        thread.start()
        return thread