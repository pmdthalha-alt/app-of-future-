#!/usr/bin/env python3
"""
Authentication Module - Complete authentication system
JWT tokens, OAuth2, API keys, session management
"""

from typing import Dict, Any, Optional, List, Tuple
import jwt
import secrets
import hashlib
import time
import json
import re
import base64
import hmac
import uuid
from datetime import datetime, timedelta
from pathlib import Path
from functools import wraps
from utils.logger import get_logger

try:
    from flask import request, jsonify, g, session
    FLASK_AVAILABLE = True
except ImportError:
    FLASK_AVAILABLE = False


class AuthenticationManager:
    """
    Complete authentication system with multiple auth methods
    """
    
    def __init__(self, config: Dict[str, Any]):
        """
        Initialize Authentication Manager
        
        Args:
            config: Authentication configuration
        """
        self.config = config
        self.logger = get_logger()
        
        # JWT settings
        self.secret_key = config.get("jwt_secret", secrets.token_hex(32))
        self.algorithm = config.get("algorithm", "HS256")
        self.access_token_expire = config.get("access_token_expire", 3600)  # 1 hour
        self.refresh_token_expire = config.get("refresh_token_expire", 604800)  # 7 days
        
        # API key settings
        self.api_key_prefix = config.get("api_key_prefix", "ak_")
        self.api_key_length = config.get("api_key_length", 32)
        
        # Session settings
        self.session_expire = config.get("session_expire", 86400)  # 24 hours
        
        # Storage (in production, use Redis/database)
        self.tokens: Dict[str, Dict] = {}
        self.api_keys: Dict[str, Dict] = {}
        self.sessions: Dict[str, Dict] = {}
        self.users: Dict[str, Dict] = {}
        self.blacklisted_tokens: set = set()
        
        # Password policy
        self.min_password_length = config.get("min_password_length", 8)
        self.require_uppercase = config.get("require_uppercase", True)
        self.require_lowercase = config.get("require_lowercase", True)
        self.require_numbers = config.get("require_numbers", True)
        self.require_special = config.get("require_special", True)
        
        # Rate limiting for auth
        self.failed_attempts: Dict[str, List[float]] = {}
        self.max_failed_attempts = config.get("max_failed_attempts", 5)
        self.lockout_duration = config.get("lockout_duration", 900)  # 15 minutes
        
        self.logger.info("Authentication Manager initialized")
    
    def create_user(self, username: str, password: str, email: str = None, 
                    role: str = "user", metadata: Dict = None) -> Tuple[bool, str]:
        """
        Create a new user
        
        Args:
            username: Username
            password: Plain text password
            email: User email
            role: User role
            metadata: Additional user data
            
        Returns:
            Tuple of (success, message/user_id)
        """
        # Validate username
        if not self._validate_username(username):
            return False, "Invalid username. Use 3-50 alphanumeric characters or underscores."
        
        # Check if user exists
        if username in self.users:
            return False, "Username already exists"
        
        # Validate password
        is_valid, message = self._validate_password(password)
        if not is_valid:
            return False, message
        
        # Validate email if provided
        if email and not self._validate_email(email):
            return False, "Invalid email format"
        
        # Check email uniqueness
        if email:
            for user in self.users.values():
                if user.get("email") == email:
                    return False, "Email already registered"
        
        # Create user
        user_id = str(uuid.uuid4())
        self.users[username] = {
            "id": user_id,
            "username": username,
            "password_hash": self._hash_password(password),
            "email": email,
            "role": role,
            "metadata": metadata or {},
            "created_at": datetime.utcnow().isoformat(),
            "updated_at": datetime.utcnow().isoformat(),
            "is_active": True,
            "is_verified": False,
            "last_login": None,
            "failed_attempts": 0,
            "locked_until": None
        }
        
        self.logger.info(f"User created: {username} ({user_id})")
        return True, user_id
    
    def authenticate(self, username: str, password: str) -> Tuple[bool, Dict]:
        """
        Authenticate user and return tokens
        
        Args:
            username: Username
            password: Plain text password
            
        Returns:
            Tuple of (success, token_data)
        """
        # Check rate limiting
        if self._is_locked_out(username):
            return False, {"error": "Account temporarily locked due to too many failed attempts"}
        
        # Get user
        user = self.users.get(username)
        if not user:
            self._record_failed_attempt(username)
            return False, {"error": "Invalid credentials"}
        
        # Check if user is active
        if not user.get("is_active", False):
            return False, {"error": "Account is deactivated"}
        
        # Verify password
        if not self._verify_password(password, user["password_hash"]):
            self._record_failed_attempt(username)
            return False, {"error": "Invalid credentials"}
        
        # Clear failed attempts on success
        self.failed_attempts.pop(username, None)
        
        # Update last login
        user["last_login"] = datetime.utcnow().isoformat()
        user["failed_attempts"] = 0
        
        # Generate tokens
        access_token = self._generate_access_token(user)
        refresh_token = self._generate_refresh_token(user)
        
        # Store tokens
        self.tokens[access_token] = {
            "user_id": user["id"],
            "username": username,
            "type": "access",
            "created_at": datetime.utcnow().isoformat(),
            "expires_at": (datetime.utcnow() + timedelta(seconds=self.access_token_expire)).isoformat()
        }
        
        self.tokens[refresh_token] = {
            "user_id": user["id"],
            "username": username,
            "type": "refresh",
            "created_at": datetime.utcnow().isoformat(),
            "expires_at": (datetime.utcnow() + timedelta(seconds=self.refresh_token_expire)).isoformat()
        }
        
        self.logger.info(f"User authenticated: {username}")
        
        return True, {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": "Bearer",
            "expires_in": self.access_token_expire,
            "user": {
                "id": user["id"],
                "username": user["username"],
                "email": user.get("email"),
                "role": user.get("role")
            }
        }
    
    def refresh_access_token(self, refresh_token: str) -> Tuple[bool, Dict]:
        """
        Refresh access token using refresh token
        
        Args:
            refresh_token: Refresh token
            
        Returns:
            Tuple of (success, new_token_data)
        """
        # Check if token is blacklisted
        if refresh_token in self.blacklisted_tokens:
            return False, {"error": "Token has been revoked"}
        
        # Get token data
        token_data = self.tokens.get(refresh_token)
        if not token_data:
            return False, {"error": "Invalid refresh token"}
        
        # Check token type
        if token_data.get("type") != "refresh":
            return False, {"error": "Invalid token type"}
        
        # Check expiration
        expires_at = datetime.fromisoformat(token_data["expires_at"])
        if datetime.utcnow() > expires_at:
            self.tokens.pop(refresh_token, None)
            return False, {"error": "Refresh token expired"}
        
        # Get user
        user = None
        for u in self.users.values():
            if u["id"] == token_data["user_id"]:
                user = u
                break
        
        if not user or not user.get("is_active", False):
            return False, {"error": "User not found or inactive"}
        
        # Revoke old refresh token
        self.tokens.pop(refresh_token, None)
        self.blacklisted_tokens.add(refresh_token)
        
        # Generate new tokens
        new_access_token = self._generate_access_token(user)
        new_refresh_token = self._generate_refresh_token(user)
        
        # Store new tokens
        self.tokens[new_access_token] = {
            "user_id": user["id"],
            "type": "access",
            "created_at": datetime.utcnow().isoformat(),
            "expires_at": (datetime.utcnow() + timedelta(seconds=self.access_token_expire)).isoformat()
        }
        
        self.tokens[new_refresh_token] = {
            "user_id": user["id"],
            "type": "refresh",
            "created_at": datetime.utcnow().isoformat(),
            "expires_at": (datetime.utcnow() + timedelta(seconds=self.refresh_token_expire)).isoformat()
        }
        
        return True, {
            "access_token": new_access_token,
            "refresh_token": new_refresh_token,
            "token_type": "Bearer",
            "expires_in": self.access_token_expire
        }
    
    def verify_token(self, token: str) -> Optional[Dict]:
        """
        Verify access token
        
        Args:
            token: JWT token
            
        Returns:
            Token data if valid, None otherwise
        """
        # Check if token is blacklisted
        if token in self.blacklisted_tokens:
            return None
        
        # Get token data
        token_data = self.tokens.get(token)
        if not token_data:
            return None
        
        # Check token type
        if token_data.get("type") != "access":
            return None
        
        # Check expiration
        expires_at = datetime.fromisoformat(token_data["expires_at"])
        if datetime.utcnow() > expires_at:
            self.tokens.pop(token, None)
            return None
        
        # Get user
        user = None
        for u in self.users.values():
            if u["id"] == token_data["user_id"]:
                user = u
                break
        
        if not user or not user.get("is_active", False):
            return None
        
        return {
            "user_id": user["id"],
            "username": user["username"],
            "email": user.get("email"),
            "role": user.get("role"),
            "token_type": "access"
        }
    
    def revoke_token(self, token: str) -> bool:
        """
        Revoke a token (logout)
        
        Args:
            token: Token to revoke
            
        Returns:
            True if revoked successfully
        """
        if token in self.tokens:
            self.blacklisted_tokens.add(token)
            self.tokens.pop(token, None)
            return True
        return False
    
    def create_api_key(self, user_id: str, name: str = None, 
                       permissions: List[str] = None, 
                       expires_in: int = None) -> Tuple[str, str]:
        """
        Create an API key for a user
        
        Args:
            user_id: User ID
            name: API key name
            permissions: List of allowed permissions
            expires_in: Expiration time in seconds
            
        Returns:
            Tuple of (api_key, key_id)
        """
        # Generate API key
        key_bytes = secrets.token_bytes(self.api_key_length)
        api_key = self.api_key_prefix + base64.urlsafe_b64encode(key_bytes).decode('utf-8')[:self.api_key_length]
        
        # Generate key ID
        key_id = str(uuid.uuid4())
        
        # Store API key
        self.api_keys[key_id] = {
            "key_hash": self._hash_api_key(api_key),
            "user_id": user_id,
            "name": name,
            "permissions": permissions or ["read"],
            "created_at": datetime.utcnow().isoformat(),
            "expires_at": (datetime.utcnow() + timedelta(seconds=expires_in)).isoformat() if expires_in else None,
            "last_used": None,
            "is_active": True
        }
        
        self.logger.info(f"API key created for user {user_id}: {key_id}")
        
        return api_key, key_id
    
    def verify_api_key(self, api_key: str) -> Optional[Dict]:
        """
        Verify an API key
        
        Args:
            api_key: API key to verify
            
        Returns:
            Key data if valid, None otherwise
        """
        for key_id, key_data in self.api_keys.items():
            if self._verify_api_key(api_key, key_data["key_hash"]):
                # Check if key is active
                if not key_data.get("is_active", True):
                    return None
                
                # Check expiration
                if key_data.get("expires_at"):
                    expires_at = datetime.fromisoformat(key_data["expires_at"])
                    if datetime.utcnow() > expires_at:
                        return None
                
                # Update last used
                key_data["last_used"] = datetime.utcnow().isoformat()
                
                # Get user
                user = None
                for u in self.users.values():
                    if u["id"] == key_data["user_id"]:
                        user = u
                        break
                
                if not user:
                    return None
                
                return {
                    "key_id": key_id,
                    "user_id": user["id"],
                    "username": user["username"],
                    "permissions": key_data.get("permissions", []),
                    "type": "api_key"
                }
        
        return None
    
    def create_session(self, user_id: str, session_data: Dict = None) -> str:
        """
        Create a new session
        
        Args:
            user_id: User ID
            session_data: Additional session data
            
        Returns:
            Session ID
        """
        session_id = str(uuid.uuid4())
        
        self.sessions[session_id] = {
            "user_id": user_id,
            "data": session_data or {},
            "created_at": datetime.utcnow().isoformat(),
            "expires_at": (datetime.utcnow() + timedelta(seconds=self.session_expire)).isoformat(),
            "last_activity": datetime.utcnow().isoformat()
        }
        
        return session_id
    
    def get_session(self, session_id: str) -> Optional[Dict]:
        """
        Get session data
        
        Args:
            session_id: Session ID
            
        Returns:
            Session data if valid, None otherwise
        """
        session_data = self.sessions.get(session_id)
        if not session_data:
            return None
        
        # Check expiration
        expires_at = datetime.fromisoformat(session_data["expires_at"])
        if datetime.utcnow() > expires_at:
            self.sessions.pop(session_id, None)
            return None
        
        # Update last activity
        session_data["last_activity"] = datetime.utcnow().isoformat()
        
        return session_data
    
    def update_session(self, session_id: str, data: Dict) -> bool:
        """
        Update session data
        
        Args:
            session_id: Session ID
            data: Data to update
            
        Returns:
            True if updated successfully
        """
        if session_id in self.sessions:
            self.sessions[session_id]["data"].update(data)
            self.sessions[session_id]["last_activity"] = datetime.utcnow().isoformat()
            return True
        return False
    
    def delete_session(self, session_id: str) -> bool:
        """
        Delete a session
        
        Args:
            session_id: Session ID
            
        Returns:
            True if deleted successfully
        """
        if session_id in self.sessions:
            del self.sessions[session_id]
            return True
        return False
    
    def cleanup_expired(self) -> Dict[str, int]:
        """
        Clean up expired tokens, sessions, and API keys
        
        Returns:
            Dictionary with counts of cleaned items
        """
        now = datetime.utcnow()
        cleaned = {"tokens": 0, "sessions": 0, "api_keys": 0}
        
        # Clean expired tokens
        expired_tokens = [
            token for token, data in self.tokens.items()
            if datetime.fromisoformat(data["expires_at"]) < now
        ]
        for token in expired_tokens:
            self.tokens.pop(token, None)
            self.blacklisted_tokens.discard(token)
        cleaned["tokens"] = len(expired_tokens)
        
        # Clean expired sessions
        expired_sessions = [
            sid for sid, data in self.sessions.items()
            if datetime.fromisoformat(data["expires_at"]) < now
        ]
        for sid in expired_sessions:
            del self.sessions[sid]
        cleaned["sessions"] = len(expired_sessions)
        
        # Clean expired API keys
        expired_keys = [
            kid for kid, data in self.api_keys.items()
            if data.get("expires_at") and datetime.fromisoformat(data["expires_at"]) < now
        ]
        for kid in expired_keys:
            del self.api_keys[kid]
        cleaned["api_keys"] = len(expired_keys)
        
        # Clean old failed attempts
        cutoff = time.time() - self.lockout_duration
        for username in list(self.failed_attempts.keys()):
            self.failed_attempts[username] = [
                t for t in self.failed_attempts[username] if t > cutoff
            ]
            if not self.failed_attempts[username]:
                del self.failed_attempts[username]
        
        if any(cleaned.values()):
            self.logger.info(f"Cleaned up: {cleaned}")
        
        return cleaned
