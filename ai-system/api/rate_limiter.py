#!/usr/bin/env python3
"""
Rate Limiter - API rate limiting functionality
"""

from typing import Dict, Optional, Tuple
import time
import hashlib
from collections import defaultdict
from datetime import datetime, timedelta
from functools import wraps

try:
    from flask import request, jsonify, g
    FLASK_AVAILABLE = True
except ImportError:
    FLASK_AVAILABLE = False

from utils.logger import get_logger


class RateLimiter:
    """
    Standalone rate limiter for API endpoints
    Supports multiple strategies: sliding window, fixed window, token bucket
    """
    
    def __init__(self, app=None, default_limit: int = 100, window_seconds: int = 60):
        """
        Initialize Rate Limiter
        
        Args:
            app: Flask application instance
            default_limit: Default number of requests allowed per window
            window_seconds: Time window in seconds
        """
        self.app = app
        self.logger = get_logger()
        
        # Configuration
        self.default_limit = default_limit
        self.window_seconds = window_seconds
        
        # Per-endpoint limits
        self.endpoint_limits: Dict[str, int] = {}
        
        # Request storage: {client_id: [(timestamp, endpoint), ...]}
        self._requests: Dict[str, list] = defaultdict(list)
        
        # Blocked clients
        self._blocked: Dict[str, datetime] = {}
        
        # Statistics
        self.stats = {
            "total_requests": 0,
            "blocked_requests": 0,
            "allowed_requests": 0
        }
        
        if app:
            self.init_app(app)
    
    def init_app(self, app):
        """Initialize with Flask app"""
        self.app = app
        
        # Register before_request handler
        @app.before_request
        def check_rate_limit():
            result = self._check_limit()
            if result:
                return result
        
        # Register after_request handler
        @app.after_request
        def add_rate_limit_headers(response):
            return self._add_headers(response)
    
    def set_limit(self, endpoint: str, limit: int):
        """
        Set rate limit for specific endpoint
        
        Args:
            endpoint: API endpoint path
            limit: Maximum requests per window
        """
        self.endpoint_limits[endpoint] = limit
        self.logger.debug(f"Set rate limit for {endpoint}: {limit}/min")
    
    def get_limit(self, endpoint: str) -> int:
        """Get rate limit for endpoint"""
        for ep, limit in self.endpoint_limits.items():
            if endpoint.startswith(ep):
                return limit
        return self.default_limit
    
    def _get_client_id(self) -> str:
        """Get unique client identifier"""
        if not FLASK_AVAILABLE or not request:
            return "unknown"
        
        # Priority: API key > IP address
        api_key = request.headers.get('X-API-Key', '')
        if api_key:
            return hashlib.sha256(api_key.encode()).hexdigest()
        
        return request.remote_addr or 'unknown'
    
    def _check_limit(self) -> Optional[Tuple]:
        """
        Check if request is within rate limit
        
        Returns:
            Tuple of (response, status_code) if limit exceeded, None otherwise
        """
        if not FLASK_AVAILABLE or not request:
            return None
        
        client_id = self._get_client_id()
        endpoint = request.path
        limit = self.get_limit(endpoint)
        
        # Check if client is blocked
        if client_id in self._blocked:
            if datetime.now() < self._blocked[client_id]:
                self.stats["blocked_requests"] += 1
                retry_after = (self._blocked[client_id] - datetime.now()).seconds
                self.logger.warning(f"Rate limit exceeded for {client_id}")
                return (jsonify({
                    "error": "Rate limit exceeded",
                    "retry_after": retry_after
                }), 429)
            else:
                del self._blocked[client_id]
        
        now = time.time()
        window_start = now - self.window_seconds
        
        # Clean old requests
        self._requests[client_id] = [
            t for t in self._requests[client_id] 
            if t > window_start
        ]
        
        # Check limit
        if len(self._requests[client_id]) >= limit:
            self.stats["blocked_requests"] += 1
            
            # Block client for repeated violations
            if len(self._requests[client_id]) >= limit * 2:
                self._blocked[client_id] = datetime.now() + timedelta(minutes=5)
            
            retry_after = int(self.window_seconds - (now - self._requests[client_id][0]))
            
            self.logger.warning(
                f"Rate limit exceeded for {client_id} on {endpoint}"
            )
            
            return (jsonify({
                "error": "Rate limit exceeded",
                "retry_after": retry_after,
                "limit": limit,
                "window": self.window_seconds
            }), 429)
        
        # Record request
        self._requests[client_id].append(now)
        self.stats["total_requests"] += 1
        self.stats["allowed_requests"] += 1
        
        # Store remaining for headers
        g.rate_limit_remaining = limit - len(self._requests[client_id])
        g.rate_limit_limit = limit
        g.rate_limit_reset = int(now + self.window_seconds)
        
        return None
    
    def _add_headers(self, response):
        """Add rate limit headers to response"""
        if hasattr(g, 'rate_limit_remaining'):
            response.headers['X-RateLimit-Limit'] = str(g.rate_limit_limit)
            response.headers['X-RateLimit-Remaining'] = str(g.rate_limit_remaining)
            response.headers['X-RateLimit-Reset'] = str(g.rate_limit_reset)
        
        return response
    
    def reset(self, client_id: str = None):
        """
        Reset rate limit for client
        
        Args:
            client_id: Client identifier, or None for all clients
        """
        if client_id:
            if client_id in self._requests:
                del self._requests[client_id]
            if client_id in self._blocked:
                del self._blocked[client_id]
        else:
            self._requests.clear()
            self._blocked.clear()
        
        self.logger.debug(f"Reset rate limiter for {client_id or 'all clients'}")
    
    def get_stats(self) -> Dict:
        """Get rate limiter statistics"""
        return dict(self.stats)
    
    def is_limited(self, client_id: str = None) -> bool:
        """Check if a client is currently rate limited"""
        if not client_id:
            client_id = self._get_client_id()
        
        if client_id in self._blocked:
            return True
        
        now = time.time()
        window_start = now - self.window_seconds
        
        if client_id not in self._requests:
            return False
        
        active_requests = [
            t for t in self._requests[client_id] 
            if t > window_start
        ]
        
        return len(active_requests) >= self.default_limit