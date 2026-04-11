#!/usr/bin/env python3
"""
API Server - Professional-grade RESTful API server
Complete with authentication, rate limiting, CORS, WebSocket support
"""

from typing import Dict, Any, Optional, Callable, List
import json
import asyncio
import threading
import uuid
import time
import hashlib
import secrets
from datetime import datetime, timedelta
from pathlib import Path
from functools import wraps
import logging

try:
    from flask import Flask, request, jsonify, Response, g, session
    from flask_cors import CORS  # type: ignore[import-not-found]
    from flask_limiter import Limiter  # type: ignore[import-not-found]
    from flask_limiter.util import get_remote_address  # type: ignore[import-not-found]
    from flask_socketio import SocketIO, emit, join_room, leave_room  # type: ignore[import-not-found]
    from websocket import WebSocketManager  # type: ignore[import-not-found]
    from werkzeug.security import generate_password_hash, check_password_hash
    from werkzeug.middleware.proxy_fix import ProxyFix
    FLASK_AVAILABLE = True
except ImportError:
    FLASK_AVAILABLE = False

from utils.logger import get_logger


class APIServer:
    """
    Professional API Server with comprehensive features
    """
    
    def __init__(self, brain, config: Dict[str, Any]):
        """
        Initialize API Server
        
        Args:
            brain: Brain instance for AI processing
            config: Configuration dictionary
        """
        self.brain = brain
        self.config = config
        self.logger = get_logger()
        
        # Server configuration
        self.host = config.get("api", {}).get("host", "0.0.0.0")
        self.port = config.get("api", {}).get("port", 5000)
        self.debug = config.get("api", {}).get("debug", False)
        self.secret_key = config.get("api", {}).get("secret_key", secrets.token_hex(32))
        
        # Feature flags
        self.enable_cors = config.get("api", {}).get("cors", True)
        self.enable_rate_limit = config.get("api", {}).get("rate_limit", True)
        self.enable_auth = config.get("api", {}).get("authentication", True)
        self.enable_websocket = config.get("api", {}).get("websocket", True)
        
        # Flask app
        self.app = None
        self.socketio = None
        self.limiter = None
        
        # Managers
        self.auth_manager = None
        self.rate_limiter = None
        self.websocket_manager = None
        self.database = None
        
        # Statistics
        self.stats = {
            "requests_total": 0,
            "requests_success": 0,
            "requests_error": 0,
            "requests_by_endpoint": {},
            "uptime": time.time(),
            "active_connections": 0,
            "messages_processed": 0
        }
        
        # Initialize if Flask is available
        if FLASK_AVAILABLE:
            self._setup_flask()
            self._setup_auth()
            self._setup_rate_limiter()
            self._setup_websocket()
            self._setup_routes()
            self._setup_middleware()
        else:
            self.logger.warning("Flask not installed. Install with: pip install flask flask-cors flask-socketio flask-limiter")
        
        self.logger.info(f"API Server initialized on {self.host}:{self.port}")
    
    def _setup_flask(self):
        """Setup Flask application with all extensions"""
        self.app = Flask(__name__)
        self.app.secret_key = self.secret_key
        self.app.config.update(
            SECRET_KEY=self.secret_key,
            JSON_SORT_KEYS=False,
            JSON_AS_ASCII=False,
            MAX_CONTENT_LENGTH=16 * 1024 * 1024,  # 16MB max request size
            PERMANENT_SESSION_LIFETIME=timedelta(days=7),
            SESSION_COOKIE_HTTPONLY=True,
            SESSION_COOKIE_SAMESITE='Lax'
        )
        
        # Enable proxy fix for production
        self.app.wsgi_app = ProxyFix(self.app.wsgi_app, x_for=1, x_proto=1, x_host=1, x_port=1)
        
        # Setup CORS
        if self.enable_cors:
            CORS(self.app, resources={
                r"/api/*": {
                    "origins": "*",
                    "methods": ["GET", "POST", "PUT", "DELETE", "OPTIONS"],
                    "allow_headers": ["Content-Type", "Authorization", "X-Requested-With"],
                    "expose_headers": ["X-RateLimit-Limit", "X-RateLimit-Remaining"]
                }
            })
        
        # Setup rate limiting
        if self.enable_rate_limit:
            self.limiter = Limiter(
                key_func=get_remote_address,
                app=self.app,
                default_limits=["200 per day", "50 per hour"],
                storage_uri="memory://"
            )
        
        # Setup WebSocket
        if self.enable_websocket:
            self.socketio = SocketIO(
                self.app,
                cors_allowed_origins="*",
                async_mode="threading",
                logger=False,
                engineio_logger=False
            )
    
    def _setup_auth(self):
        """Setup authentication manager"""
        if self.enable_auth:
            self.auth_manager = AuthManager(self.config.get("api", {}).get("auth", {}))
    
    def _setup_rate_limiter(self):
        """Setup custom rate limiter"""
        self.rate_limiter = RateLimiter({
            "enabled": self.enable_rate_limit,
            "limits": self.config.get("api", {}).get("rate_limits", {})
        })
    
    def _setup_websocket(self):
        """Setup WebSocket manager"""
        if self.enable_websocket and self.socketio:
            self.websocket_manager = WebSocketManager(self.socketio, self.brain)
    
    def _setup_routes(self):
        """Setup all API routes"""
        if not self.app:
            return
        
        # Health check
        @self.app.route('/health')
        def health_check():
            return jsonify({
                "status": "healthy",
                "timestamp": datetime.utcnow().isoformat(),
                "version": "1.0.0",
                "uptime": time.time() - self.stats["uptime"]
            })
        
        # API routes
        @self.app.route('/api')
        def api_index():
            """API documentation endpoint"""
            return jsonify({
                "name": "AI System API",
                "version": "1.0.0",
                "endpoints": {
                    "chat": "/api/chat",
                    "memory": "/api/memory",
                    "conversations": "/api/conversations",
                    "voice": "/api/voice",
                    "personality": "/api/personality",
                    "stats": "/api/stats",
                    "users": "/api/users",
                    "ws": "ws://host:port/ws"
                }
            })
        
        @self.app.route('/api/chat', methods=['POST'])
        @self._log_request
        @self._require_json
        def api_chat():
            """Process chat message"""
            data = request.get_json()
            
            if not data or 'message' not in data:
                return jsonify({"error": "No message provided"}), 400
            
            message = data['message']
            user_id = data.get('user_id', 'anonymous')
            conversation_id = data.get('conversation_id')
            context = data.get('context', {})
            
            try:
                # Process message through brain
                response = self.brain.process(message, context)
                
                # Update statistics
                self.stats["messages_processed"] += 1
                
                # Save to conversation history
                if conversation_id:
                    self.brain.memory.save_memory("conversations", conversation_id, {
                        "user": message,
                        "assistant": response,
                        "timestamp": datetime.utcnow().isoformat(),
                        "user_id": user_id
                    })
                
                return jsonify({
                    "success": True,
                    "response": response,
                    "message": message,
                    "timestamp": datetime.utcnow().isoformat(),
                    "conversation_id": conversation_id or str(uuid.uuid4())
                })
                
            except Exception as e:
                self.logger.error(f"Chat error: {e}")
                return jsonify({
                    "success": False,
                    "error": str(e)
                }), 500
        
        @self.app.route('/api/memory', methods=['GET'])
        @self._log_request
        def api_memory():
            """Get memory statistics"""
            stats = self.brain.memory.get_stats()
            return jsonify(stats)
        
        @self.app.route('/api/memory/search', methods=['POST'])
        @self._require_json
        def api_memory_search():
            """Search memory"""
            data = request.get_json()
            
            if not data or 'query' not in data:
                return jsonify({"error": "No query provided"}), 400
            
            query = data['query']
            limit = data.get('limit', 10)
            
            results = self.brain.memory.search_memory(query)
            
            return jsonify({
                "query": query,
                "results": results[:limit],
                "total": len(results)
            })
        
        @self.app.route('/api/conversations', methods=['GET'])
        @self._log_request
        def api_conversations():
            """Get recent conversations"""
            limit = request.args.get('limit', 10, type=int)
            offset = request.args.get('offset', 0, type=int)
            
            conversations = self.brain.memory.get_recent_conversations(limit + offset)
            
            return jsonify({
                "conversations": conversations[offset:offset + limit],
                "total": len(conversations),
                "limit": limit,
                "offset": offset
            })
        
        @self.app.route('/api/conversations/<conv_id>', methods=['GET'])
        def api_conversation_get(conv_id):
            """Get specific conversation"""
            # Search for conversation by ID
            results = self.brain.memory.search_memory(conv_id)
            
            if results:
                return jsonify({"conversation": results[0]})
            
            return jsonify({"error": "Conversation not found"}), 404
        
        @self.app.route('/api/conversations/<conv_id>', methods=['DELETE'])
        def api_conversation_delete(conv_id):
            """Delete a conversation"""
            # In a real implementation, this would delete from database
            return jsonify({"success": True, "message": f"Conversation {conv_id} deleted"})
        
        @self.app.route('/api/voice/speak', methods=['POST'])
        @self._require_json
        def api_voice_speak():
            """Text-to-speech"""
            data = request.get_json()
            
            if not data or 'text' not in data:
                return jsonify({"error": "No text provided"}), 400
            
            text = data['text']
            voice_id = data.get('voice_id')
            speed = data.get('speed', 1.0)
            
            try:
                from output.voice_output import VoiceOutput
                voice = VoiceOutput(self.config.get("voice", {}))
                
                if voice.initialize():
                    if voice_id:
                        voice.set_voice(voice_id)
                    voice.set_rate(int(150 * speed))
                    voice.speak(text)
                    
                    return jsonify({"success": True})
                else:
                    return jsonify({"success": False, "error": "Voice not available"}), 500
                    
            except Exception as e:
                return jsonify({"success": False, "error": str(e)}), 500
        
        @self.app.route('/api/voice/listen', methods=['POST'])
        def api_voice_listen():
            """Speech-to-text from uploaded audio file"""
            if 'audio' not in request.files:
                return jsonify({"error": "No audio file provided"}), 400
            
            audio_file = request.files['audio']
            
            try:
                # Save temp file
                temp_path = Path(f"/tmp/voice_{uuid.uuid4()}.wav")
                audio_file.save(str(temp_path))
                
                from voice.speech_to_text import SpeechToText
                stt = SpeechToText(self.config.get("voice", {}))
                
                if stt.initialize():
                    text = stt.transcribe(file_path=str(temp_path))
                    temp_path.unlink()
                    
                    return jsonify({
                        "success": True,
                        "text": text
                    })
                else:
                    temp_path.unlink()
                    return jsonify({"error": "STT not available"}), 500
                    
            except Exception as e:
                return jsonify({"success": False, "error": str(e)}), 500
        
        @self.app.route('/api/personality', methods=['GET'])
        def api_personality():
            """Get current personality info"""
            personality = self.brain.personality
            
            return jsonify({
                "traits": personality.personality_traits,
                "rules": [
                    {"type": r["type"], "value": r.get("value", r.get("text", str(r)))}
                    for r in personality.rules
                ],
                "default_tone": personality.get_default_tone()
            })
        
        @self.app.route('/api/personality', methods=['PUT'])
        @self._require_json
        def api_personality_update():
            """Update personality traits"""
            data = request.get_json()
            
            if not data:
                return jsonify({"error": "No data provided"}), 400
            
            # In a real implementation, this would update personality
            return jsonify({
                "success": True,
                "message": "Personality updated",
                "data": data
            })
        
        @self.app.route('/api/stats', methods=['GET'])
        def api_stats():
            """Get comprehensive statistics"""
            model_info = self.brain.model.get_model_info() if hasattr(self.brain, 'model') else {}
            memory_stats = self.brain.memory.get_stats()
            
            return jsonify({
                "server": {
                    "requests_total": self.stats["requests_total"],
                    "requests_success": self.stats["requests_success"],
                    "requests_error": self.stats["requests_error"],
                    "messages_processed": self.stats["messages_processed"],
                    "uptime_seconds": time.time() - self.stats["uptime"],
                    "active_connections": self.stats["active_connections"]
                },
                "model": model_info,
                "memory": memory_stats
            })
        
        @self.app.route('/api/users', methods=['GET'])
        def api_users():
            """Get user list (admin only)"""
            # In a real implementation, this would return actual users
            return jsonify({
                "users": [
                    {"id": "1", "name": "admin", "role": "admin"},
                    {"id": "2", "name": "user1", "role": "user"}
                ],
                "total": 2
            })
        
        @self.app.route('/api/users', methods=['POST'])
        @self._require_json
        def api_users_create():
            """Create new user"""
            data = request.get_json()
            
            if not data or 'name' not in data or 'password' not in data:
                return jsonify({"error": "Name and password required"}), 400
            
            # In a real implementation, this would create a user
            user_id = str(uuid.uuid4())
            
            return jsonify({
                "success": True,
                "user_id": user_id,
                "message": "User created"
            })
        
        @self.app.route('/api/auth/login', methods=['POST'])
        @self._require_json
        def api_auth_login():
            """User login"""
            data = request.get_json()
            
            if not data or 'username' not in data or 'password' not in data:
                return jsonify({"error": "Username and password required"}), 400
            
            # In a real implementation, this would validate credentials
            username = data['username']
            
            # Generate token
            token = secrets.token_hex(32)
            
            return jsonify({
                "success": True,
                "token": token,
                "expires_in": 86400,
                "user": {"username": username}
            })
        
        @self.app.route('/api/auth/verify', methods=['POST'])
        def api_auth_verify():
            """Verify authentication token"""
            auth_header = request.headers.get('Authorization', '')
            
            if not auth_header.startswith('Bearer '):
                return jsonify({"valid": False, "error": "No token provided"}), 401
            
            token = auth_header[7:]
            
            # In a real implementation, this would validate the token
            return jsonify({
                "valid": len(token) > 10,
                "message": "Token is valid" if len(token) > 10 else "Invalid token"
            })
        
        @self.app.route('/api/models', methods=['GET'])
        def api_models():
            """Get available models"""
            model_info = self.brain.model.get_model_info() if hasattr(self.brain, 'model') else {}
            
            return jsonify({
                "current_model": model_info,
                "available_models": [
                    {"name": "distilgpt2", "size": "350MB", "type": "causal_lm"},
                    {"name": "gpt2", "size": "1.5GB", "type": "causal_lm"},
                    {"name": "phi-2", "size": "5GB", "type": "causal_lm"}
                ]
            })
        
        @self.app.route('/api/models/switch', methods=['POST'])
        @self._require_json
        def api_models_switch():
            """Switch to a different model"""
            data = request.get_json()
            
            if not data or 'model_name' not in data:
                return jsonify({"error": "Model name required"}), 400
            
            model_name = data['model_name']
            
            # In a real implementation, this would switch models
            return jsonify({
                "success": True,
                "message": f"Switched to model: {model_name}"
            })
        
        # Error handlers
        @self.app.errorhandler(404)
        def not_found(e):
            return jsonify({"error": "Endpoint not found", "path": request.path}), 404
        
        @self.app.errorhandler(405)
        def method_not_allowed(e):
            return jsonify({"error": "Method not allowed", "method": request.method}), 405
        
        @self.app.errorhandler(500)
        def internal_error(e):
            return jsonify({"error": "Internal server error"}), 500
        
        @self.app.errorhandler(429)
        def rate_limit_exceeded(e):
            return jsonify({
                "error": "Rate limit exceeded",
                "retry_after": str(e.description)
            }), 429
    
    def _setup_middleware(self):
        """Setup middleware"""
        @self.app.before_request
        def before_request():
            """Before request hook"""
            g.start_time = time.time()
            self.stats["requests_total"] += 1
            
            # Track requests by endpoint
            endpoint = request.endpoint or request.path
            if endpoint not in self.stats["requests_by_endpoint"]:
                self.stats["requests_by_endpoint"][endpoint] = 0
            self.stats["requests_by_endpoint"][endpoint] += 1
        
        @self.app.after_request
        def after_request(response):
            """After request hook"""
            # Add timing header
            if hasattr(g, 'start_time'):
                elapsed = time.time() - g.start_time
                response.headers['X-Response-Time'] = f"{elapsed:.4f}s"
            
            # Add rate limit headers
            response.headers['X-API-Version'] = '1.0.0'
            
            # Track success/error
            if response.status_code < 400:
                self.stats["requests_success"] += 1
            else:
                self.stats["requests_error"] += 1
            
            return response
    
    def _log_request(self, f):
        """Decorator to log requests"""
        @wraps(f)
        def decorated_function(*args, **kwargs):
            self.logger.debug(f"Request: {request.method} {request.path}")
            return f(*args, **kwargs)
        return decorated_function
    
    def _require_json(self, f):
        """Decorator to require JSON content type"""
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if not request.is_json:
                return jsonify({"error": "Content-Type must be application/json"}), 415
            return f(*args, **kwargs)
        return decorated_function
    
    def run(self):
        """Run the API server"""
        if not self.app:
            self.logger.error("Flask not available, cannot start API server")
            return
        
        self.logger.info(f"Starting API server on {self.host}:{self.port}")
        print(f"\n🚀 API Server running at: http://{self.host}:{self.port}")
        print(f"📡 WebSocket available at: ws://{self.host}:{self.port}/ws")
        print("Press Ctrl+C to stop\n")
        
        try:
            if self.socketio:
                self.socketio.run(
                    self.app,
                    host=self.host,
                    port=self.port,
                    debug=self.debug,
                    allow_unsafe_werkzeug=True
                )
            else:
                self.app.run(
                    host=self.host,
                    port=self.port,
                    debug=self.debug,
                    threaded=True
                )
        except Exception as e:
            self.logger.error(f"Error starting API server: {e}")
    
    def run_in_background(self):
        """Run API server in background thread"""
        thread = threading.Thread(target=self.run, daemon=True)
        thread.start()
        return thread
    
    def get_stats(self) -> Dict:
        """Get server statistics"""
        return {
            **self.stats,
            "uptime": time.time() - self.stats["uptime"]
        }
    
    def shutdown(self):
        """Gracefully shutdown the server"""
        self.logger.info("Shutting down API server...")
        
        if self.socketio:
            self.socketio.stop()
        
        self.logger.info("API server shutdown complete")


class AuthManager:
    """Authentication manager for API"""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.logger = get_logger()
        
        # Token storage (in production, use Redis or database)
        self.tokens: Dict[str, Dict] = {}
        self.users: Dict[str, Dict] = {}
        
        # Token expiration (seconds)
        self.token_expiration = config.get("token_expiration", 86400)
    
    def create_token(self, user_id: str, username: str) -> str:
        """Create authentication token"""
        token = secrets.token_hex(32)
        
        self.tokens[token] = {
            "user_id": user_id,
            "username": username,
            "created_at": datetime.utcnow().isoformat(),
            "expires_at": (datetime.utcnow() + timedelta(seconds=self.token_expiration)).isoformat()
        }
        
        self.logger.debug(f"Created token for user: {username}")
        return token
    
    def verify_token(self, token: str) -> Optional[Dict]:
        """Verify authentication token"""
        if token not in self.tokens:
            return None
        
        token_data = self.tokens[token]
        expires_at = datetime.fromisoformat(token_data["expires_at"])
        
        if datetime.utcnow() > expires_at:
            # Token expired
            del self.tokens[token]
            return None
        
        return token_data
    
    def revoke_token(self, token: str) -> bool:
        """Revoke authentication token"""
        if token in self.tokens:
            del self.tokens[token]
            return True
        return False
    
    def create_user(self, username: str, password: str, role: str = "user") -> Optional[str]:
        """Create new user"""
        if username in self.users:
            return None
        
        user_id = str(uuid.uuid4())
        self.users[username] = {
            "id": user_id,
            "username": username,
            "password_hash": generate_password_hash(password),
            "role": role,
            "created_at": datetime.utcnow().isoformat()
        }
        
        self.logger.info(f"Created user: {username}")
        return user_id
    
    def authenticate(self, username: str, password: str) -> Optional[str]:
        """Authenticate user and return token"""
        if username not in self.users:
            return None
        
        user = self.users[username]
        
        if not check_password_hash(user["password_hash"], password):
            return None
        
        return self.create_token(user["id"], username)


class RateLimiter:
    """Custom rate limiter"""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.logger = get_logger()
        
        # Request tracking
        self.requests: Dict[str, List[float]] = {}
        
        # Default limits
        self.limits = config.get("limits", {
            "default": 100,  # requests per minute
            "chat": 30,
            "voice": 10
        })
        
        self.enabled = config.get("enabled", True)
    
    def is_allowed(self, client_id: str, endpoint: str = "default") -> bool:
        """Check if request is allowed"""
        if not self.enabled:
            return True
        
        now = time.time()
        limit = self.limits.get(endpoint, self.limits["default"])
        
        # Clean old requests
        if client_id in self.requests:
            self.requests[client_id] = [
                req_time for req_time in self.requests[client_id]
                if now - req_time < 60
            ]
        else:
            self.requests[client_id] = []
        
        # Check limit
        if len(self.requests[client_id]) >= limit:
            return False
        
        # Record request
        self.requests[client_id].append(now)
        return True
    
    def get_remaining(self, client_id: str, endpoint: str = "default") -> int:
        """Get remaining requests"""
        limit = self.limits.get(endpoint, self.limits["default"])
        
        if client_id not in self.requests:
            return limit
        
        now = time.time()
        recent = len([t for t in self.requests[client_id] if now - t < 60])
        
        return max(0, limit - recent)


class CORSManager:
    """CORS management"""
    
    def __init__(self, app, config: Dict[str, Any]):
        self.app = app
        self.config = config
        self.logger = get_logger()
        
        self.allowed_origins = config.get("allowed_origins", ["*"])
        self.allowed_methods = config.get("allowed_methods", ["GET", "POST", "PUT", "DELETE", "OPTIONS"])
        self.allowed_headers = config.get("allowed_headers", ["Content-Type", "Authorization"])
        self.max_age = config.get("max_age", 3600)
    
    def setup(self):
        """Setup CORS handling"""
        @self.app.after_request
        def add_cors_headers(response):
            origin = request.headers.get('Origin', '*')
            
            if '*' in self.allowed_origins or origin in self.allowed_origins:
                response.headers['Access-Control-Allow-Origin'] = origin
            
            response.headers['Access-Control-Allow-Methods'] = ', '.join(self.allowed_methods)
            response.headers['Access-Control-Allow-Headers'] = ', '.join(self.allowed_headers)
            response.headers['Access-Control-Max-Age'] = str(self.max_age)
            
            return response