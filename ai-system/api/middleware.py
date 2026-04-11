#!/usr/bin/env python3
"""
Middleware - Request/response processing pipeline
"""

from typing import Dict, Any, Optional, Callable, List
import time
import json
import hashlib
import re
from datetime import datetime
from functools import wraps
from utils.logger import get_logger

try:
    from flask import request, jsonify, g
    FLASK_AVAILABLE = True
except ImportError:
    FLASK_AVAILABLE = False


class MiddlewareManager:
    """
    Manages middleware pipeline for request/response processing
    """
    
    def __init__(self, app=None):
        """
        Initialize Middleware Manager
        
        Args:
            app: Flask application instance
        """
        self.app = app
        self.logger = get_logger()
        
        # Middleware stack
        self.middlewares: List[Dict] = []
        
        # Registered middleware
        self._middlewares = {}
        
        # Statistics
        self.stats = {
            "requests_processed": 0,
            "total_processing_time": 0,
            "middleware_times": {}
        }
        
        if app:
            self.init_app(app)
    
    def init_app(self, app):
        """Initialize with Flask app"""
        self.app = app
        
        # Register built-in middleware
        self.register('request_logger', RequestLoggerMiddleware())
        self.register('response_timer', ResponseTimerMiddleware())
        self.register('security', SecurityMiddleware())
        self.register('cors', CORSMiddleware())
        self.register('compression', CompressionMiddleware())
        self.register('validation', ValidationMiddleware())
        self.register('error_handler', ErrorHandlerMiddleware())
        
        # Apply middleware to app
        self._apply_middleware()
    
    def register(self, name: str, middleware):
        """
        Register a middleware
        
        Args:
            name: Middleware name
            middleware: Middleware instance
        """
        self._middlewares[name] = middleware
        self.logger.debug(f"Registered middleware: {name}")
    
    def use(self, name: str, enabled: bool = True, order: int = None):
        """
        Add middleware to stack
        
        Args:
            name: Middleware name
            enabled: Whether middleware is enabled
            order: Order in stack (lower = earlier)
        """
        if name not in self._middlewares:
            self.logger.warning(f"Middleware not found: {name}")
            return
        
        entry = {
            "name": name,
            "enabled": enabled,
            "order": order or len(self.middlewares)
        }
        
        self.middlewares.append(entry)
        self.middlewares.sort(key=lambda x: x["order"])
    
    def _apply_middleware(self):
        """Apply middleware to Flask app"""
        if not self.app:
            return
        
        # Before request
        @self.app.before_request
        def before_request():
            g.start_time = time.time()
            g.middlewares_applied = []
            
            for middleware_entry in self.middlewares:
                if not middleware_entry["enabled"]:
                    continue
                
                middleware = self._middlewares.get(middleware_entry["name"])
                if middleware and hasattr(middleware, 'before_request'):
                    start = time.time()
                    result = middleware.before_request()
                    elapsed = time.time() - start
                    
                    g.middlewares_applied.append({
                        "name": middleware_entry["name"],
                        "time": elapsed
                    })
                    
                    if result is not None:
                        return result
        
        # After request
        @self.app.after_request
        def after_request(response):
            for middleware_entry in reversed(self.middlewares):
                if not middleware_entry["enabled"]:
                    continue
                
                middleware = self._middlewares.get(middleware_entry["name"])
                if middleware and hasattr(middleware, 'after_request'):
                    response = middleware.after_request(response)
            
            # Update stats
            self.stats["requests_processed"] += 1
            if hasattr(g, 'start_time'):
                self.stats["total_processing_time"] += time.time() - g.start_time
            
            return response
    
    def get_stats(self) -> Dict:
        """Get middleware statistics"""
        avg_time = 0
        if self.stats["requests_processed"] > 0:
            avg_time = self.stats["total_processing_time"] / self.stats["requests_processed"]
        
        return {
            **self.stats,
            "average_processing_time": avg_time
        }


class RequestLoggerMiddleware:
    """Logs incoming requests"""
    
    def __init__(self):
        self.logger = get_logger()
        self.skip_paths = ['/health', '/static', '/favicon.ico']
    
    def before_request(self):
        """Log request details"""
        if request.path in self.skip_paths:
            return None
        
        self.logger.debug(f"Request: {request.method} {request.path}")
        self.logger.debug(f"IP: {request.remote_addr}")
        self.logger.debug(f"User-Agent: {request.headers.get('User-Agent', 'Unknown')}")
        
        return None


class ResponseTimerMiddleware:
    """Times request processing"""
    
    def after_request(self, response):
        """Add timing header"""
        if hasattr(g, 'start_time'):
            elapsed = time.time() - g.start_time
            response.headers['X-Response-Time'] = f"{elapsed:.4f}s"
        
        return response


class SecurityMiddleware:
    """Security-related middleware"""
    
    def __init__(self):
        self.allowed_methods = ['GET', 'POST', 'PUT', 'DELETE', 'PATCH', 'OPTIONS']
        self.max_content_length = 10 * 1024 * 1024  # 10MB
    
    def before_request(self):
        """Security checks"""
        # Check method
        if request.method not in self.allowed_methods:
            return jsonify({"error": "Method not allowed"}), 405
        
        # Check content length
        if request.content_length and request.content_length > self.max_content_length:
            return jsonify({"error": "Request too large"}), 413
        
        # Add security headers
        g.security_headers = {
            'X-Content-Type-Options': 'nosniff',
            'X-Frame-Options': 'DENY',
            'X-XSS-Protection': '1; mode=block',
            'Strict-Transport-Security': 'max-age=31536000; includeSubDomains',
            'Cache-Control': 'no-store, no-cache, must-revalidate',
            'Pragma': 'no-cache'
        }
        
        return None
    
    def after_request(self, response):
        """Add security headers"""
        if hasattr(g, 'security_headers'):
            for header, value in g.security_headers.items():
                response.headers[header] = value
        
        return response


class CORSMiddleware:
    """CORS handling"""
    
    def __init__(self, allowed_origins=None, allowed_methods=None, allowed_headers=None):
        self.allowed_origins = allowed_origins or ['*']
        self.allowed_methods = allowed_methods or ['GET', 'POST', 'PUT', 'DELETE', 'OPTIONS']
        self.allowed_headers = allowed_headers or ['Content-Type', 'Authorization', 'X-Requested-With']
        self.max_age = 3600
    
    def before_request(self):
        """Handle preflight requests"""
        if request.method == 'OPTIONS':
            response = self._create_cors_response()
            return response
        
        return None
    
    def after_request(self, response):
        """Add CORS headers"""
        return self._create_cors_response(response)
    
    def _create_cors_response(self, response=None):
        """Create CORS response"""
        if response is None:
            response = jsonify({})
        
        origin = request.headers.get('Origin', '*')
        
        if '*' in self.allowed_origins or origin in self.allowed_origins:
            response.headers['Access-Control-Allow-Origin'] = origin
        
        response.headers['Access-Control-Allow-Methods'] = ', '.join(self.allowed_methods)
        response.headers['Access-Control-Allow-Headers'] = ', '.join(self.allowed_headers)
        response.headers['Access-Control-Max-Age'] = str(self.max_age)
        
        return response


class CompressionMiddleware:
    """Response compression"""
    
    def __init__(self, min_size=500):
        self.min_size = min_size
    
    def after_request(self, response):
        """Compress response if applicable"""
        # Only compress JSON responses over minimum size
        if response.content_length and response.content_length < self.min_size:
            return response
        
        if 'application/json' not in response.content_type:
            return response
        
        # Mark as compressible (Flask-Compress would handle actual compression)
        response.headers['Vary'] = 'Accept-Encoding'
        
        return response


class ValidationMiddleware:
    """Input validation"""
    
    def __init__(self):
        self.validators = {}
    
    def add_validator(self, endpoint: str, validator: Callable):
        """Add validator for endpoint"""
        if endpoint not in self.validators:
            self.validators[endpoint] = []
        self.validators[endpoint].append(validator)
    
    def before_request(self):
        """Validate request"""
        endpoint = request.endpoint
        
        if endpoint in self.validators:
            for validator in self.validators[endpoint]:
                try:
                    if not validator(request):
                        return jsonify({"error": "Validation failed"}), 400
                except ValueError as e:
                    return jsonify({"error": str(e)}), 400
        
        return None


class ErrorHandlerMiddleware:
    """Centralized error handling"""
    
    def after_request(self, response):
        """Handle errors in response"""
        if response.status_code >= 400:
            # Log error
            logger = get_logger()
            logger.error(f"Error response: {response.status_code} - {request.path}")
            
            # Modify error response for consistency
            if response.is_json:
                data = response.get_json()
                data['timestamp'] = datetime.utcnow().isoformat()
                data['path'] = request.path
                
                if 'X-Request-ID' in request.headers:
                    data['request_id'] = request.headers['X-Request-ID']
                
                response = jsonify(data)
        
        return response


class RateLimitMiddleware:
    """Rate limiting middleware"""
    
    def __init__(self, limits=None):
        self.limits = limits or {
            'default': 100,  # per minute
            '/api/chat': 30,
            '/api/voice': 10
        }
        self.requests = {}
    
    def before_request(self):
        """Check rate limit"""
        client_id = self._get_client_id()
        endpoint = self._get_effective_endpoint()
        
        limit = self.limits.get(endpoint, self.limits.get('default'))
        
        now = time.time()
        window_start = now - 60
        
        if client_id not in self.requests:
            self.requests[client_id] = []
        
        # Clean old requests
        self.requests[client_id] = [t for t in self.requests[client_id] if t > window_start]
        
        if len(self.requests[client_id]) >= limit:
            return jsonify({
                "error": "Rate limit exceeded",
                "retry_after": 60
            }), 429
        
        self.requests[client_id].append(now)
        
        return None
    
    def after_request(self, response):
        """Add rate limit headers"""
        client_id = self._get_client_id()
        endpoint = self._get_effective_endpoint()
        limit = self.limits.get(endpoint, self.limits.get('default'))
        
        remaining = limit
        if client_id in self.requests:
            remaining = max(0, limit - len(self.requests[client_id]))
        
        response.headers['X-RateLimit-Limit'] = str(limit)
        response.headers['X-RateLimit-Remaining'] = str(remaining)
        
        return response
    
    def _get_client_id(self):
        """Get client identifier"""
        # Use API key if available, otherwise IP
        api_key = request.headers.get('X-API-Key')
        if api_key:
            return hashlib.sha256(api_key.encode()).hexdigest()
        
        return request.remote_addr or 'unknown'
    
    def _get_effective_endpoint(self):
        """Get effective endpoint for rate limiting"""
        path = request.path
        
        for endpoint in self.limits:
            if endpoint != 'default' and path.startswith(endpoint):
                return endpoint
        
        return 'default'


class AuthenticationMiddleware:
    """Authentication middleware"""
    
    def __init__(self, auth_manager=None, exclude_paths=None):
        self.auth_manager = auth_manager
        self.exclude_paths = exclude_paths or [
            '/health',
            '/api',
            '/api/auth/login',
            '/api/auth/register',
            '/static'
        ]
    
    def before_request(self):
        """Check authentication"""
        # Skip excluded paths
        for path in self.exclude_paths:
            if request.path.startswith(path):
                return None
        
        # Check for auth token
        auth_header = request.headers.get('Authorization', '')
        
        if not auth_header.startswith('Bearer '):
            return jsonify({"error": "Authentication required"}), 401
        
        token = auth_header[7:]
        
        if not self.auth_manager:
            return None
        
        token_data = self.auth_manager.verify_token(token)
        
        if not token_data:
            return jsonify({"error": "Invalid or expired token"}), 401
        
        # Store user info in g
        g.user = token_data
        
        return None


class CacheMiddleware:
    """Response caching"""
    
    def __init__(self, cache_store=None, ttl=300):
        self.cache_store = cache_store or {}
        self.ttl = ttl
    
    def before_request(self):
        """Check cache for GET requests"""
        if request.method != 'GET':
            return None
        
        cache_key = self._get_cache_key()
        
        if cache_key in self.cache_store:
            cached = self.cache_store[cache_key]
            
            if time.time() - cached['time'] < self.ttl:
                response = jsonify(cached['data'])
                response.headers['X-Cache'] = 'HIT'
                return response
        
        return None
    
    def after_request(self, response):
        """Cache GET responses"""
        if request.method == 'GET' and response.status_code == 200:
            cache_key = self._get_cache_key()
            
            self.cache_store[cache_key] = {
                'data': response.get_json() if response.is_json else None,
                'time': time.time()
            }
            
            response.headers['X-Cache'] = 'MISS'
        
        return response
    
    def _get_cache_key(self):
        """Generate cache key"""
        return f"{request.path}:{request.query_string.decode()}"
    
    def clear(self):
        """Clear cache"""
        self.cache_store.clear()


class RequestIDMiddleware:
    """Add request ID for tracing"""
    
    def before_request(self):
        """Generate or extract request ID"""
        request_id = request.headers.get('X-Request-ID')
        
        if not request_id:
            request_id = hashlib.md5(
                f"{time.time()}{request.remote_addr}{request.path}".encode()
            ).hexdigest()[:16]
        
        g.request_id = request_id
        
        return None
    
    def after_request(self, response):
        """Add request ID to response"""
        if hasattr(g, 'request_id'):
            response.headers['X-Request-ID'] = g.request_id
        
        return response