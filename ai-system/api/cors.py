#!/usr/bin/env python3
"""
CORS Manager - Cross-Origin Resource Sharing handling
"""

from typing import Dict, List, Optional, Set
from functools import wraps

try:
    from flask import request, jsonify, make_response
    FLASK_AVAILABLE = True
except ImportError:
    FLASK_AVAILABLE = False

from utils.logger import get_logger


class CORSManager:
    """
    Standalone CORS manager for API endpoints
    Handles cross-origin requests with configurable policies
    """
    
    def __init__(self, app=None):
        """
        Initialize CORS Manager
        
        Args:
            app: Flask application instance
        """
        self.app = app
        self.logger = get_logger()
        
        # Default configuration
        self.allowed_origins: List[str] = ['*']
        self.allowed_methods: List[str] = ['GET', 'POST', 'PUT', 'DELETE', 'PATCH', 'OPTIONS']
        self.allowed_headers: List[str] = ['Content-Type', 'Authorization', 'X-Requested-With', 'X-API-Key']
        self.expose_headers: List[str] = ['X-RateLimit-Limit', 'X-RateLimit-Remaining', 'X-RateLimit-Reset', 'X-Response-Time']
        self.allow_credentials: bool = True
        self.max_age: int = 3600
        
        # Per-route overrides
        self._route_configs: Dict[str, Dict] = {}
        
        # Statistics
        self.stats = {
            "cors_requests": 0,
            "preflight_requests": 0,
            "blocked_requests": 0,
            "allowed_origins_count": set()
        }
        
        if app:
            self.init_app(app)
    
    def init_app(self, app):
        """Initialize with Flask app"""
        self.app = app
        
        # Register before_request handler for CORS
        @app.before_request
        def handle_cors():
            result = self._handle_preflight()
            if result:
                return result
        
        # Register after_request handler to add CORS headers
        @app.after_request
        def add_cors_headers(response):
            return self._add_cors_headers(response)
    
    def configure(
        self,
        allowed_origins: List[str] = None,
        allowed_methods: List[str] = None,
        allowed_headers: List[str] = None,
        expose_headers: List[str] = None,
        allow_credentials: bool = None,
        max_age: int = None
    ):
        """
        Configure CORS settings
        
        Args:
            allowed_origins: List of allowed origins (use '*' for all)
            allowed_methods: List of allowed HTTP methods
            allowed_headers: List of allowed request headers
            expose_headers: List of headers to expose to client
            allow_credentials: Whether to allow credentials
            max_age: Preflight cache duration in seconds
        """
        if allowed_origins is not None:
            self.allowed_origins = allowed_origins
        if allowed_methods is not None:
            self.allowed_methods = allowed_methods
        if allowed_headers is not None:
            self.allowed_headers = allowed_headers
        if expose_headers is not None:
            self.expose_headers = expose_headers
        if allow_credentials is not None:
            self.allow_credentials = allow_credentials
        if max_age is not None:
            self.max_age = max_age
        
        self.logger.info(f"CORS configured: origins={self.allowed_origins}")
    
    def allow_origin(self, *origins: str):
        """
        Decorator to allow specific origins for a route
        
        Usage:
            @cors.allow_origin('https://example.com')
            def my_route():
                pass
        """
        def decorator(f):
            @wraps(f)
            def decorated_function(*args, **kwargs):
                # Store origin in request context
                if not hasattr(request, 'cors_override'):
                    request.cors_override = {}
                request.cors_override['allowed_origins'] = list(origins)
                return f(*args, **kwargs)
            return decorated_function
        return decorator
    
    def _is_origin_allowed(self, origin: str) -> bool:
        """
        Check if origin is allowed
        
        Args:
            origin: Origin header value
            
        Returns:
            True if origin is allowed
        """
        if not origin:
            return False
        
        # Wildcard allows all
        if '*' in self.allowed_origins:
            return True
        
        # Check exact match
        if origin in self.allowed_origins:
            return True
        
        # Check pattern match (simple wildcard subdomain support)
        for allowed in self.allowed_origins:
            if allowed.startswith('*.'):
                # Extract base domain
                base_domain = allowed[2:]
                # Check if origin ends with base domain
                if origin.endswith(base_domain) or origin == base_domain:
                    return True
        
        return False
    
    def _handle_preflight(self):
        """
        Handle CORS preflight OPTIONS request
        
        Returns:
            Response if preflight, None otherwise
        """
        if not FLASK_AVAILABLE or not request:
            return None
        
        # Only handle OPTIONS requests
        if request.method != 'OPTIONS':
            return None
        
        origin = request.headers.get('Origin', '')
        
        # Check if this is a CORS request
        if not origin:
            return None
        
        self.stats["preflight_requests"] += 1
        
        # Check if origin is allowed
        if not self._is_origin_allowed(origin):
            self.stats["blocked_requests"] += 1
            self.logger.warning(f"CORS preflight blocked for origin: {origin}")
            return self._create_error_response(origin)
        
        # Create preflight response
        response = make_response('')
        response = self._add_cors_headers(response)
        
        # Add preflight-specific headers
        requested_method = request.headers.get('Access-Control-Request-Method', '')
        requested_headers = request.headers.get('Access-Control-Request-Headers', '')
        
        if requested_method:
            response.headers['Allow'] = requested_method
        
        response.headers['Access-Control-Max-Age'] = str(self.max_age)
        
        return response, 204
    
    def _add_cors_headers(self, response):
        """
        Add CORS headers to response
        
        Args:
            response: Flask response object
            
        Returns:
            Response with CORS headers
        """
        if not FLASK_AVAILABLE or not request:
            return response
        
        origin = request.headers.get('Origin', '')
        
        # Check for route-level override
        cors_origins = self.allowed_origins
        if hasattr(request, 'cors_override') and 'allowed_origins' in request.cors_override:
            cors_origins = request.cors_override['allowed_origins']
        
        # Determine the origin to use
        if '*' in cors_origins:
            response.headers['Access-Control-Allow-Origin'] = '*'
        elif origin and origin in cors_origins:
            response.headers['Access-Control-Allow-Origin'] = origin
        elif origin and self._is_origin_allowed(origin):
            response.headers['Access-Control-Allow-Origin'] = origin
        
        # Add other CORS headers
        response.headers['Access-Control-Allow-Methods'] = ', '.join(self.allowed_methods)
        response.headers['Access-Control-Allow-Headers'] = ', '.join(self.allowed_headers)
        response.headers['Access-Control-Expose-Headers'] = ', '.join(self.expose_headers)
        
        if self.allow_credentials:
            response.headers['Access-Control-Allow-Credentials'] = 'true'
        
        # Add Vary header for caching
        response.headers['Vary'] = 'Origin'
        
        # Track statistics
        self.stats["cors_requests"] += 1
        if origin:
            self.stats["allowed_origins_count"].add(origin)
        
        return response
    
    def _create_error_response(self, origin: str):
        """
        Create CORS error response
        
        Args:
            origin: The origin that was blocked
            
        Returns:
            Error response tuple
        """
        response = jsonify({
            "error": "CORS policy violation",
            "message": f"Origin '{origin}' is not allowed"
        })
        response.status_code = 403
        return response
    
    def get_stats(self) -> Dict:
        """Get CORS statistics"""
        return {
            "cors_requests": self.stats["cors_requests"],
            "preflight_requests": self.stats["preflight_requests"],
            "blocked_requests": self.stats["blocked_requests"],
            "unique_origins": len(self.stats["allowed_origins_count"])
        }
    
    def add_origin(self, origin: str):
        """
        Add an origin to the allowed list
        
        Args:
            origin: Origin to add
        """
        if origin not in self.allowed_origins:
            self.allowed_origins.append(origin)
            self.logger.debug(f"Added origin to CORS allowlist: {origin}")
    
    def remove_origin(self, origin: str):
        """
        Remove an origin from the allowed list
        
        Args:
            origin: Origin to remove
        """
        if origin in self.allowed_origins:
            self.allowed_origins.remove(origin)
            self.logger.debug(f"Removed origin from CORS allowlist: {origin}")
    
    def is_origin_allowed(self, origin: str) -> bool:
        """
        Check if an origin is allowed
        
        Args:
            origin: Origin to check
            
        Returns:
            True if origin is allowed
        """
        return self._is_origin_allowed(origin)