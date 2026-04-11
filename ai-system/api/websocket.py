#!/usr/bin/env python3
"""
WebSocket Manager - Real-time bidirectional communication
"""

from typing import Dict, Any, Optional, Callable
import json
import time
import uuid
import threading
from datetime import datetime
from utils.logger import get_logger

try:
    from flask_socketio import SocketIO, emit, join_room, leave_room  # type: ignore[import-not-found]
    SOCKETIO_AVAILABLE = True
except ImportError:
    SOCKETIO_AVAILABLE = False


class WebSocketManager:
    """
    Manages WebSocket connections for real-time communication
    """
    
    def __init__(self, socketio: SocketIO, brain):
        """
        Initialize WebSocket Manager
        
        Args:
            socketio: Flask-SocketIO instance
            brain: Brain instance for AI processing
        """
        self.socketio = socketio
        self.brain = brain
        self.logger = get_logger()
        
        # Connection tracking
        self.connections: Dict[str, Dict] = {}
        self.rooms: Dict[str, set] = {}
        
        # Message handlers
        self.handlers: Dict[str, Callable] = {}
        
        # Statistics
        self.stats = {
            "total_connections": 0,
            "active_connections": 0,
            "messages_sent": 0,
            "messages_received": 0
        }
        
        self._setup_handlers()
        self.logger.info("WebSocket Manager initialized")
    
    def _setup_handlers(self):
        """Setup WebSocket event handlers"""
        if not SOCKETIO_AVAILABLE or not self.socketio:
            return
        
        @self.socketio.on('connect')
        def handle_connect():
            """Handle client connection"""
            session_id = request.sid
            
            self.connections[session_id] = {
                "connected_at": datetime.utcnow().isoformat(),
                "last_activity": time.time(),
                "user_id": None,
                "room": None,
                "metadata": {}
            }
            
            self.stats["total_connections"] += 1
            self.stats["active_connections"] = len(self.connections)
            
            self.logger.info(f"Client connected: {session_id}")
            
            emit('connected', {
                "session_id": session_id,
                "timestamp": datetime.utcnow().isoformat(),
                "message": "Connected to AI System"
            })
        
        @self.socketio.on('disconnect')
        def handle_disconnect():
            """Handle client disconnection"""
            session_id = request.sid
            
            if session_id in self.connections:
                # Leave room if in one
                conn = self.connections[session_id]
                if conn["room"] and conn["room"] in self.rooms:
                    self.rooms[conn["room"]].discard(session_id)
                
                del self.connections[session_id]
            
            self.stats["active_connections"] = len(self.connections)
            
            self.logger.info(f"Client disconnected: {session_id}")
        
        @self.socketio.on('chat_message')
        def handle_chat_message(data):
            """Handle chat message"""
            session_id = request.sid
            
            if session_id not in self.connections:
                emit('error', {"message": "Not connected"})
                return
            
            message = data.get('message', '')
            conversation_id = data.get('conversation_id')
            
            if not message:
                emit('error', {"message": "No message provided"})
                return
            
            self.stats["messages_received"] += 1
            
            # Update last activity
            self.connections[session_id]["last_activity"] = time.time()
            
            # Send typing indicator
            emit('typing_start', {"status": "typing"})
            
            try:
                # Process message
                response = self.brain.process(message)
                
                # Send response
                emit('chat_response', {
                    "response": response,
                    "message": message,
                    "timestamp": datetime.utcnow().isoformat(),
                    "conversation_id": conversation_id or str(uuid.uuid4())
                })
                
                self.stats["messages_sent"] += 1
                
            except Exception as e:
                emit('error', {"message": str(e)})
            
            finally:
                emit('typing_end', {"status": "done"})
        
        @self.socketio.on('join_room')
        def handle_join_room(data):
            """Handle joining a room"""
            session_id = request.sid
            room_name = data.get('room')
            
            if not room_name:
                emit('error', {"message": "Room name required"})
                return
            
            # Leave current room if any
            if session_id in self.connections:
                current_room = self.connections[session_id].get("room")
                if current_room and current_room in self.rooms:
                    self.rooms[current_room].discard(session_id)
                    leave_room(current_room)
            
            # Join new room
            join_room(room_name)
            
            if room_name not in self.rooms:
                self.rooms[room_name] = set()
            self.rooms[room_name].add(session_id)
            
            if session_id in self.connections:
                self.connections[session_id]["room"] = room_name
            
            emit('room_joined', {
                "room": room_name,
                "members": len(self.rooms[room_name])
            })
            
            # Notify room members
            self.socketio.emit('user_joined', {
                "session_id": session_id,
                "room": room_name
            }, room=room_name)
        
        @self.socketio.on('leave_room')
        def handle_leave_room(data):
            """Handle leaving a room"""
            session_id = request.sid
            room_name = data.get('room')
            
            if room_name and room_name in self.rooms:
                self.rooms[room_name].discard(session_id)
                leave_room(room_name)
                
                if session_id in self.connections:
                    self.connections[session_id]["room"] = None
                
                emit('room_left', {"room": room_name})
                
                # Notify room members
                self.socketio.emit('user_left', {
                    "session_id": session_id,
                    "room": room_name
                }, room=room_name)
        
        @self.socketio.on('voice_message')
        def handle_voice_message(data):
            """Handle voice message (audio data)"""
            session_id = request.sid
            
            if session_id not in self.connections:
                emit('error', {"message": "Not connected"})
                return
            
            audio_data = data.get('audio')
            
            if not audio_data:
                emit('error', {"message": "No audio data"})
                return
            
            try:
                # Process voice (in a real implementation, this would use STT)
                emit('voice_response', {
                    "status": "processed",
                    "message": "Voice message received"
                })
                
            except Exception as e:
                emit('error', {"message": str(e)})
        
        @self.socketio.on('ping')
        def handle_ping():
            """Handle ping for connection health"""
            emit('pong', {"timestamp": datetime.utcnow().isoformat()})
        
        @self.socketio.on('authenticate')
        def handle_authenticate(data):
            """Handle authentication"""
            session_id = request.sid
            
            token = data.get('token')
            
            if not token:
                emit('auth_error', {"message": "No token provided"})
                return
            
            # In a real implementation, validate token
            if session_id in self.connections:
                self.connections[session_id]["authenticated"] = True
                self.connections[session_id]["user_id"] = data.get('user_id')
            
            emit('authenticated', {"status": "success"})
    
    def broadcast(self, message: str, room: Optional[str] = None):
        """
        Broadcast message to clients
        
        Args:
            message: Message to broadcast
            room: Optional room to broadcast to
        """
        data = {
            "message": message,
            "timestamp": datetime.utcnow().isoformat()
        }
        
        if room:
            self.socketio.emit('broadcast', data, room=room)
        else:
            self.socketio.emit('broadcast', data)
        
        self.stats["messages_sent"] += 1
    
    def send_to_user(self, session_id: str, message: str, event: str = 'message'):
        """
        Send message to specific user
        
        Args:
            session_id: User session ID
            message: Message to send
            event: Event name
        """
        if session_id in self.connections:
            self.socketio.emit(event, {
                "message": message,
                "timestamp": datetime.utcnow().isoformat()
            }, room=session_id)
            
            self.stats["messages_sent"] += 1
    
    def get_connection_count(self) -> int:
        """Get number of active connections"""
        return len(self.connections)
    
    def get_stats(self) -> Dict:
        """Get WebSocket statistics"""
        return {
            **self.stats,
            "rooms": {room: len(members) for room, members in self.rooms.items()}
        }
    
    def cleanup_inactive(self, timeout: int = 3600):
        """
        Clean up inactive connections
        
        Args:
            timeout: Inactivity timeout in seconds
        """
        now = time.time()
        to_remove = []
        
        for session_id, conn in self.connections.items():
            if now - conn["last_activity"] > timeout:
                to_remove.append(session_id)
        
        for session_id in to_remove:
            if session_id in self.connections:
                self.socketio.disconnect(session_id)
                del self.connections[session_id]
        
        if to_remove:
            self.logger.info(f"Cleaned up {len(to_remove)} inactive connections")


# Import request for socketio
try:
    from flask import request
except ImportError:
    request = None