#!/usr/bin/env python3
"""
Routes - API endpoint definitions and handlers
Complete RESTful API with comprehensive endpoints
"""

from typing import Dict, Any, Optional, List
import json
import uuid
import time
from datetime import datetime
from pathlib import Path
from functools import wraps
from utils.logger import get_logger

try:
    from flask import Blueprint, request, jsonify, send_file, make_response, Response
    from werkzeug.utils import secure_filename
    FLASK_AVAILABLE = True
except ImportError:
    FLASK_AVAILABLE = False


def setup_routes(app, brain, config):
    """
    Setup all API routes
    
    Args:
        app: Flask application
        brain: Brain instance
        config: Configuration dictionary
    """
    if not FLASK_AVAILABLE:
        return
    
    logger = get_logger()
    
    # Create API blueprint
    api = Blueprint('api', __name__, url_prefix='/api/v1')
    
    # ==========================================
    # HEALTH & INFO ENDPOINTS
    # ==========================================
    
    @api.route('/health')
    def health_check():
        """Comprehensive health check"""
        health = {
            "status": "healthy",
            "timestamp": datetime.utcnow().isoformat(),
            "version": "1.0.0",
            "uptime": time.time() - app.config.get('start_time', time.time()),
            "components": {
                "brain": "ok" if brain else "not_loaded",
                "memory": "ok" if brain and brain.memory else "not_loaded",
                "model": "ok" if brain and brain.model and brain.model.is_loaded else "not_loaded"
            }
        }
        return jsonify(health)
    
    @api.route('/info')
    def api_info():
        """API information and available endpoints"""
        return jsonify({
            "name": "AI System API",
            "version": "1.0.0",
            "description": "Professional AI assistant with personality, memory, and voice capabilities",
            "base_url": "/api/v1",
            "documentation": "/api/v1/docs",
            "endpoints": {
                "chat": {
                    "POST /chat": "Send a message and get AI response",
                    "GET /conversations": "List conversations",
                    "GET /conversations/<id>": "Get specific conversation",
                    "DELETE /conversations/<id>": "Delete conversation"
                },
                "memory": {
                    "GET /memory": "Get memory statistics",
                    "POST /memory/search": "Search memory",
                    "GET /memory/<category>": "Get memory by category",
                    "PUT /memory/<category>/<key>": "Save memory entry",
                    "DELETE /memory/<category>/<key>": "Delete memory entry"
                },
                "voice": {
                    "POST /voice/speak": "Text-to-speech",
                    "POST /voice/listen": "Speech-to-text from audio file",
                    "GET /voice/voices": "List available voices"
                },
                "personality": {
                    "GET /personality": "Get current personality",
                    "PUT /personality": "Update personality"
                },
                "models": {
                    "GET /models": "List available models",
                    "POST /models/switch": "Switch active model"
                },
                "admin": {
                    "GET /stats": "Get system statistics",
                    "GET /logs": "Get system logs",
                    "POST /backup": "Create backup",
                    "POST /restore": "Restore from backup"
                },
                "auth": {
                    "POST /auth/login": "User login",
                    "POST /auth/register": "User registration",
                    "POST /auth/logout": "User logout",
                    "POST /auth/refresh": "Refresh token"
                }
            }
        })
    
    @api.route('/docs')
    def api_docs():
        """API documentation"""
        return jsonify({
            "openapi": "3.0.0",
            "info": {
                "title": "AI System API",
                "version": "1.0.0",
                "description": "Professional AI assistant API"
            },
            "paths": {
                "/chat": {
                    "post": {
                        "summary": "Send message to AI",
                        "parameters": [
                            {"name": "message", "in": "body", "required": True, "type": "string"},
                            {"name": "conversation_id", "in": "body", "type": "string"}
                        ],
                        "responses": {
                            "200": {"description": "AI response"},
                            "400": {"description": "Invalid request"}
                        }
                    }
                }
            }
        })
    
    # ==========================================
    # CHAT ENDPOINTS
    # ==========================================
    
    @api.route('/chat', methods=['POST'])
    def chat():
        """
        Send a message to the AI and get a response
        ---
        Request Body:
            message: User message (required)
            conversation_id: Optional conversation ID
            user_id: Optional user ID
            context: Optional context dictionary
        """
        data = request.get_json()
        
        if not data or 'message' not in data:
            return jsonify({"error": "Message is required"}), 400
        
        message = data['message']
        conversation_id = data.get('conversation_id', str(uuid.uuid4()))
        user_id = data.get('user_id', 'anonymous')
        context = data.get('context', {})
        
        # Validate message length
        if len(message) > 10000:
            return jsonify({"error": "Message too long (max 10000 characters)"}), 400
        
        try:
            # Process message
            response = brain.process(message, context)
            
            # Save to memory
            if brain.memory:
                brain.memory.add_conversation(message, response, {
                    "user_id": user_id,
                    "conversation_id": conversation_id
                })
            
            return jsonify({
                "success": True,
                "response": response,
                "message": message,
                "conversation_id": conversation_id,
                "timestamp": datetime.utcnow().isoformat(),
                "processing_time": context.get('processing_time', 0)
            })
            
        except Exception as e:
            logger.error(f"Chat error: {e}")
            return jsonify({"error": str(e)}), 500
    
    @api.route('/chat/stream', methods=['POST'])
    def chat_stream():
        """Stream AI response (Server-Sent Events)"""
        data = request.get_json()
        
        if not data or 'message' not in data:
            return jsonify({"error": "Message is required"}), 400
        
        def generate():
            message = data['message']
            
            # Process and stream response character by character
            response = brain.process(message)
            
            for char in response:
                yield f"data: {json.dumps({'char': char})}\n\n"
                time.sleep(0.02)
            
            yield f"data: {json.dumps({'done': True})}\n\n"
        
        return Response(generate(), mimetype='text/event-stream')
    
    # ==========================================
    # CONVERSATION ENDPOINTS
    # ==========================================
    
    @api.route('/conversations', methods=['GET'])
    def get_conversations():
        """Get list of conversations"""
        limit = request.args.get('limit', 10, type=int)
        offset = request.args.get('offset', 0, type=int)
        user_id = request.args.get('user_id', None)
        
        if not brain.memory:
            return jsonify({"conversations": [], "total": 0})
        
        conversations = brain.memory.get_recent_conversations(limit + offset)
        
        # Filter by user_id if provided
        if user_id:
            conversations = [c for c in conversations if c.get('metadata', {}).get('user_id') == user_id]
        
        return jsonify({
            "conversations": conversations[offset:offset + limit],
            "total": len(conversations),
            "limit": limit,
            "offset": offset
        })
    
    @api.route('/conversations/<conv_id>', methods=['GET'])
    def get_conversation(conv_id):
        """Get specific conversation"""
        if not brain.memory:
            return jsonify({"error": "Memory not available"}), 500
        
        results = brain.memory.search_memory(conv_id)
        
        if results:
            return jsonify({"conversation": results[0]})
        
        return jsonify({"error": "Conversation not found"}), 404
    
    @api.route('/conversations/<conv_id>', methods=['DELETE'])
    def delete_conversation(conv_id):
        """Delete a conversation"""
        # In a real implementation, this would delete from database
        return jsonify({
            "success": True,
            "message": f"Conversation {conv_id} deleted"
        })
    
    @api.route('/conversations/<conv_id>/messages', methods=['GET'])
    def get_conversation_messages(conv_id):
        """Get messages for a conversation"""
        limit = request.args.get('limit', 50, type=int)
        offset = request.args.get('offset', 0, type=int)
        
        # Search for messages in this conversation
        if brain.memory:
            results = brain.memory.search_memory(conv_id)
            return jsonify({
                "messages": results[offset:offset + limit],
                "total": len(results)
            })
        
        return jsonify({"messages": [], "total": 0})
    
    # ==========================================
    # MEMORY ENDPOINTS
    # ==========================================
    
    @api.route('/memory', methods=['GET'])
    def get_memory():
        """Get memory statistics"""
        if not brain.memory:
            return jsonify({"error": "Memory not available"}), 500
        
        stats = brain.memory.get_stats()
        return jsonify(stats)
    
    @api.route('/memory/search', methods=['POST'])
    def search_memory():
        """Search memory"""
        data = request.get_json()
        
        if not data or 'query' not in data:
            return jsonify({"error": "Query is required"}), 400
        
        query = data['query']
        limit = data.get('limit', 10)
        
        if not brain.memory:
            return jsonify({"results": [], "total": 0})
        
        results = brain.memory.search_memory(query)
        
        return jsonify({
            "query": query,
            "results": results[:limit],
            "total": len(results)
        })
    
    @api.route('/memory/<category>', methods=['GET'])
    def get_memory_category(category):
        """Get memory entries by category"""
        if not brain.memory:
            return jsonify({"entries": []})
        
        entries = brain.memory.get_memory(category)
        return jsonify({
            "category": category,
            "entries": entries
        })
    
    @api.route('/memory/<category>/<key>', methods=['PUT'])
    def save_memory_entry(category, key):
        """Save a memory entry"""
        data = request.get_json()
        
        if not data or 'value' not in data:
            return jsonify({"error": "Value is required"}), 400
        
        if not brain.memory:
            return jsonify({"error": "Memory not available"}), 500
        
        brain.memory.save_memory(category, key, data['value'])
        
        return jsonify({
            "success": True,
            "category": category,
            "key": key,
            "value": data['value']
        })
    
    @api.route('/memory/<category>/<key>', methods=['DELETE'])
    def delete_memory_entry(category, key):
        """Delete a memory entry"""
        if not brain.memory:
            return jsonify({"error": "Memory not available"}), 500
        
        brain.memory.long_term_memory.get(category, {}).pop(key, None)
        
        return jsonify({
            "success": True,
            "message": f"Deleted {category}.{key}"
        })
    
    # ==========================================
    # VOICE ENDPOINTS
    # ==========================================
    
    @api.route('/voice/speak', methods=['POST'])
    def voice_speak():
        """Text-to-speech"""
        data = request.get_json()
        
        if not data or 'text' not in data:
            return jsonify({"error": "Text is required"}), 400
        
        text = data['text']
        voice_id = data.get('voice_id')
        speed = data.get('speed', 1.0)
        
        try:
            from output.voice_output import VoiceOutput
            
            voice = VoiceOutput(config.get("voice", {}))
            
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
    
    @api.route('/voice/listen', methods=['POST'])
    def voice_listen():
        """Speech-to-text from uploaded audio file"""
        if 'audio' not in request.files:
            return jsonify({"error": "Audio file is required"}), 400
        
        audio_file = request.files['audio']
        language = request.form.get('language', 'en')
        
        try:
            # Save temp file
            temp_path = Path(f"/tmp/voice_{uuid.uuid4()}.wav")
            audio_file.save(str(temp_path))
            
            from voice.speech_to_text import SpeechToText
            
            stt = SpeechToText({**config.get("voice", {}), "language": language})
            
            if stt.initialize():
                text = stt.transcribe(file_path=str(temp_path))
                temp_path.unlink()
                
                return jsonify({
                    "success": True,
                    "text": text,
                    "language": language
                })
            else:
                temp_path.unlink()
                return jsonify({"error": "STT not available"}), 500
                
        except Exception as e:
            return jsonify({"success": False, "error": str(e)}), 500
    
    @api.route('/voice/voices', methods=['GET'])
    def get_voices():
        """Get available voices"""
        try:
            from output.voice_output import VoiceOutput
            
            voice = VoiceOutput(config.get("voice", {}))
            
            if voice.initialize():
                voices = voice.get_available_voices()
                return jsonify({"voices": voices})
            
            return jsonify({"voices": []})
            
        except Exception as e:
            return jsonify({"error": str(e)}), 500
    
    # ==========================================
    # PERSONALITY ENDPOINTS
    # ==========================================
    
    @api.route('/personality', methods=['GET'])
    def get_personality():
        """Get current personality configuration"""
        personality = brain.personality
        
        return jsonify({
            "traits": personality.personality_traits,
            "rules": [
                {"type": r["type"], "value": r.get("value", r.get("text", str(r)))}
                for r in personality.rules
            ],
            "default_tone": personality.get_default_tone()
        })
    
    @api.route('/personality', methods=['PUT'])
    def update_personality():
        """Update personality traits"""
        data = request.get_json()
        
        if not data:
            return jsonify({"error": "No data provided"}), 400
        
        # Update traits
        if 'traits' in data:
            brain.personality.personality_traits = data['traits']
        
        # Update rules
        if 'rules' in data:
            brain.personality.rules = data['rules']
        
        return jsonify({
            "success": True,
            "message": "Personality updated",
            "traits": brain.personality.personality_traits,
            "rules": brain.personality.rules
        })
    
    # ==========================================
    # MODEL ENDPOINTS
    # ==========================================
    
    @api.route('/models', methods=['GET'])
    def get_models():
        """Get available and current models"""
        model_info = brain.model.get_model_info() if hasattr(brain, 'model') else {}
        
        return jsonify({
            "current_model": model_info,
            "available_models": [
                {"name": "distilgpt2", "size": "350MB", "type": "causal_lm", "description": "Small, fast model"},
                {"name": "gpt2", "size": "1.5GB", "type": "causal_lm", "description": "Medium model"},
                {"name": "phi-2", "size": "5GB", "type": "causal_lm", "description": "Large, powerful model"}
            ]
        })
    
    @api.route('/models/switch', methods=['POST'])
    def switch_model():
        """Switch to a different model"""
        data = request.get_json()
        
        if not data or 'model_name' not in data:
            return jsonify({"error": "Model name is required"}), 400
        
        model_name = data['model_name']
        
        # In a real implementation, this would switch models
        return jsonify({
            "success": True,
            "message": f"Switched to model: {model_name}",
            "model": model_name
        })
    
    @api.route('/models/load', methods=['POST'])
    def load_model():
        """Load a model"""
        data = request.get_json()
        
        if not data or 'model_path' not in data:
            return jsonify({"error": "Model path is required"}), 400
        
        model_path = data['model_path']
        
        try:
            # Reload model
            brain.model.model_path = Path(model_path)
            brain.model.load()
            
            return jsonify({
                "success": True,
                "message": f"Loaded model from: {model_path}",
                "model_info": brain.model.get_model_info()
            })
            
        except Exception as e:
            return jsonify({"success": False, "error": str(e)}), 500
    
    # ==========================================
    # ADMIN & STATS ENDPOINTS
    # ==========================================
    
    @api.route('/stats', methods=['GET'])
    def get_stats():
        """Get comprehensive system statistics"""
        model_info = brain.model.get_model_info() if hasattr(brain, 'model') else {}
        memory_stats = brain.memory.get_stats() if hasattr(brain, 'memory') else {}
        
        return jsonify({
            "server": {
                "uptime_seconds": time.time() - app.config.get('start_time', time.time()),
                "requests_total": getattr(app, 'requests_total', 0),
                "requests_success": getattr(app, 'requests_success', 0),
                "requests_error": getattr(app, 'requests_error', 0)
            },
            "model": model_info,
            "memory": memory_stats,
            "brain": {
                "personality_traits": len(brain.personality.personality_traits),
                "rules": len(brain.personality.rules)
            }
        })
    
    @api.route('/logs', methods=['GET'])
    def get_logs():
        """Get system logs"""
        limit = request.args.get('limit', 100, type=int)
        level = request.args.get('level', 'INFO')
        
        # In a real implementation, this would read from log files
        return jsonify({
            "logs": [
                {"level": "INFO", "message": "System started", "timestamp": datetime.utcnow().isoformat()},
                {"level": "INFO", "message": "Model loaded", "timestamp": datetime.utcnow().isoformat()}
            ],
            "total": 2,
            "limit": limit
        })
    
    @api.route('/backup', methods=['POST'])
    def create_backup():
        """Create system backup"""
        backup_dir = Path("./backups")
        backup_dir.mkdir(exist_ok=True)
        
        timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        backup_file = backup_dir / f"backup_{timestamp}.json"
        
        backup_data = {
            "timestamp": timestamp,
            "version": "1.0.0",
            "memory": brain.memory.long_term_memory if brain.memory else {},
            "conversations": brain.memory.conversations if brain.memory else [],
            "contacts": brain.memory.contacts if brain.memory else {},
            "personality": {
                "traits": brain.personality.personality_traits,
                "rules": brain.personality.rules
            }
        }
        
        with open(backup_file, 'w') as f:
            json.dump(backup_data, f, indent=2)
        
        return jsonify({
            "success": True,
            "backup_file": str(backup_file),
            "size": backup_file.stat().st_size
        })
    
    @api.route('/restore', methods=['POST'])
    def restore_backup():
        """Restore from backup"""
        data = request.get_json()
        
        if not data or 'backup_file' not in data:
            return jsonify({"error": "Backup file path is required"}), 400
        
        backup_file = Path(data['backup_file'])
        
        if not backup_file.exists():
            return jsonify({"error": "Backup file not found"}), 404
        
        try:
            with open(backup_file, 'r') as f:
                backup_data = json.load(f)
            
            # Restore data
            if brain.memory:
                brain.memory.long_term_memory = backup_data.get('memory', {})
                brain.memory.conversations = backup_data.get('conversations', [])
                brain.memory.contacts = backup_data.get('contacts', {})
            
            return jsonify({
                "success": True,
                "message": "Backup restored successfully"
            })
            
        except Exception as e:
            return jsonify({"success": False, "error": str(e)}), 500
    
    # ==========================================
    # AUTH ENDPOINTS
    # ==========================================
    
    @api.route('/auth/login', methods=['POST'])
    def auth_login():
        """User login"""
        data = request.get_json()
        
        if not data or 'username' not in data or 'password' not in data:
            return jsonify({"error": "Username and password required"}), 400
        
        username = data['username']
        password = data['password']
        
        # In a real implementation, validate against database
        # For demo, accept any credentials
        token = str(uuid.uuid4())
        
        return jsonify({
            "success": True,
            "token": token,
            "expires_in": 86400,
            "user": {
                "username": username,
                "role": "user"
            }
        })
    
    @api.route('/auth/register', methods=['POST'])
    def auth_register():
        """User registration"""
        data = request.get_json()
        
        required_fields = ['username', 'password', 'email']
        for field in required_fields:
            if field not in data:
                return jsonify({"error": f"{field} is required"}), 400
        
        # In a real implementation, create user in database
        user_id = str(uuid.uuid4())
        
        return jsonify({
            "success": True,
            "user_id": user_id,
            "message": "User registered successfully"
        })
    
    @api.route('/auth/verify', methods=['POST'])
    def auth_verify():
        """Verify authentication token"""
        auth_header = request.headers.get('Authorization', '')
        
        if not auth_header.startswith('Bearer '):
            return jsonify({"valid": False, "error": "No token provided"}), 401
        
        token = auth_header[7:]
        
        # In a real implementation, validate token
        return jsonify({
            "valid": len(token) > 10,
            "message": "Token is valid" if len(token) > 10 else "Invalid token"
        })
    
    @api.route('/auth/logout', methods=['POST'])
    def auth_logout():
        """User logout"""
        # In a real implementation, invalidate token
        return jsonify({
            "success": True,
            "message": "Logged out successfully"
        })
    
    @api.route('/auth/refresh', methods=['POST'])
    def auth_refresh():
        """Refresh authentication token"""
        auth_header = request.headers.get('Authorization', '')
        
        if not auth_header.startswith('Bearer '):
            return jsonify({"error": "No token provided"}), 401
        
        # Generate new token
        new_token = str(uuid.uuid4())
        
        return jsonify({
            "success": True,
            "token": new_token,
            "expires_in": 86400
        })
    
    # ==========================================
    # CONTACTS ENDPOINTS
    # ==========================================
    
    @api.route('/contacts', methods=['GET'])
    def get_contacts():
        """Get all contacts"""
        if not brain.memory:
            return jsonify({"contacts": []})
        
        contacts = brain.memory.contacts
        return jsonify({
            "contacts": contacts,
            "total": len(contacts)
        })
    
    @api.route('/contacts', methods=['POST'])
    def create_contact():
        """Create new contact"""
        data = request.get_json()
        
        if not data or 'name' not in data:
            return jsonify({"error": "Name is required"}), 400
        
        contact_id = str(uuid.uuid4())
        
        if brain.memory:
            brain.memory.add_contact(data['name'], data.get('info', {}))
        
        return jsonify({
            "success": True,
            "contact_id": contact_id,
            "name": data['name']
        })
    
    @api.route('/contacts/<contact_id>', methods=['GET'])
    def get_contact(contact_id):
        """Get specific contact"""
        if brain.memory:
            contact = brain.memory.get_contact(contact_id)
            if contact:
                return jsonify({"contact": contact})
        
        return jsonify({"error": "Contact not found"}), 404
    
    @api.route('/contacts/<contact_id>', methods=['PUT'])
    def update_contact(contact_id):
        """Update contact"""
        data = request.get_json()
        
        if not data:
            return jsonify({"error": "No data provided"}), 400
        
        if brain.memory:
            brain.memory.add_contact(contact_id, data)
        
        return jsonify({
            "success": True,
            "message": "Contact updated"
        })
    
    @api.route('/contacts/<contact_id>', methods=['DELETE'])
    def delete_contact(contact_id):
        """Delete contact"""
        if brain.memory and contact_id in brain.memory.contacts:
            del brain.memory.contacts[contact_id]
        
        return jsonify({
            "success": True,
            "message": "Contact deleted"
        })
    
    # Register the blueprint
    app.register_blueprint(api)
    
    # Store start time
    app.config['start_time'] = time.time()
    
    logger.info("API routes initialized")
    
    return api