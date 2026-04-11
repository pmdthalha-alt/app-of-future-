#!/usr/bin/env python3
"""
Validators - Input validation and sanitization
"""

from typing import Dict, Any, Optional, List, Callable, Union
import re
import json
from datetime import datetime
from utils.logger import get_logger

try:
    from flask import request
    FLASK_AVAILABLE = True
except ImportError:
    FLASK_AVAILABLE = False


class ValidatorManager:
    """
    Manages input validation rules and sanitization
    """
    
    def __init__(self):
        """Initialize Validator Manager"""
        self.logger = get_logger()
        
        # Registered validators
        self.validators: Dict[str, Callable] = {}
        
        # Validation rules by endpoint
        self.rules: Dict[str, Dict] = {}
        
        # Register built-in validators
        self._register_builtin_validators()
    
    def _register_builtin_validators(self):
        """Register built-in validators"""
        self.register('required', self._validate_required)
        self.register('string', self._validate_string)
        self.register('integer', self._validate_integer)
        self.register('float', self._validate_float)
        self.register('boolean', self._validate_boolean)
        self.register('email', self._validate_email)
        self.register('url', self._validate_url)
        self.register('min_length', self._validate_min_length)
        self.register('max_length', self._validate_max_length)
        self.register('min_value', self._validate_min_value)
        self.register('max_value', self._validate_max_value)
        self.register('pattern', self._validate_pattern)
        self.register('in_list', self._validate_in_list)
        self.register('date', self._validate_date)
        self.register('datetime', self._validate_datetime)
        self.register('uuid', self._validate_uuid)
        self.register('json', self._validate_json)
        self.register('sanitize_html', self._sanitize_html)
        self.register('sanitize_sql', self._sanitize_sql)
    
    def register(self, name: str, validator: Callable):
        """
        Register a validator
        
        Args:
            name: Validator name
            validator: Validator function
        """
        self.validators[name] = validator
        self.logger.debug(f"Registered validator: {name}")
    
    def define_rules(self, endpoint: str, rules: Dict[str, Dict]):
        """
        Define validation rules for an endpoint
        
        Args:
            endpoint: Endpoint name
            rules: Validation rules dictionary
        """
        self.rules[endpoint] = rules
        self.logger.debug(f"Defined rules for endpoint: {endpoint}")
    
    def validate(self, endpoint: str, data: Dict) -> tuple:
        """
        Validate data against endpoint rules
        
        Args:
            endpoint: Endpoint name
            data: Data to validate
            
        Returns:
            Tuple of (is_valid, errors, sanitized_data)
        """
        if endpoint not in self.rules:
            return True, [], data
        
        errors = []
        sanitized = {}
        rules = self.rules[endpoint]
        
        for field, field_rules in rules.items():
            value = data.get(field)
            
            # Check required
            if field_rules.get('required', False) and value is None:
                errors.append({"field": field, "error": "This field is required"})
                continue
            
            if value is None:
                continue
            
            # Validate each rule
            for rule_name, rule_value in field_rules.items():
                if rule_name in ['required', 'description']:
                    continue
                
                validator = self.validators.get(rule_name)
                if validator:
                    is_valid, error = validator(value, rule_value)
                    
                    if not is_valid:
                        errors.append({"field": field, "error": error})
                        break
            
            # Sanitize
            if 'sanitize_html' in field_rules:
                value = self._sanitize_html(value, field_rules['sanitize_html'])[1]
            if 'sanitize_sql' in field_rules:
                value = self._sanitize_sql(value, field_rules['sanitize_sql'])[1]
            
            sanitized[field] = value
        
        return len(errors) == 0, errors, sanitized
    
    def validate_request(self, endpoint: str) -> tuple:
        """
        Validate Flask request
        
        Args:
            endpoint: Endpoint name
            
        Returns:
            Tuple of (is_valid, errors, data)
        """
        if not FLASK_AVAILABLE:
            return True, [], {}
        
        data = request.get_json(silent=True) or {}
        
        return self.validate(endpoint, data)
    
    # Built-in validators
    def _validate_required(self, value, _):
        """Validate required field"""
        if value is None or (isinstance(value, str) and not value.strip()):
            return False, "This field is required"
        return True, None
    
    def _validate_string(self, value, _):
        """Validate string type"""
        if not isinstance(value, str):
            return False, "Must be a string"
        return True, None
    
    def _validate_integer(self, value, _):
        """Validate integer type"""
        if not isinstance(value, int) or isinstance(value, bool):
            return False, "Must be an integer"
        return True, None
    
    def _validate_float(self, value, _):
        """Validate float type"""
        if not isinstance(value, (int, float)) or isinstance(value, bool):
            return False, "Must be a number"
        return True, None
    
    def _validate_boolean(self, value, _):
        """Validate boolean type"""
        if not isinstance(value, bool):
            return False, "Must be a boolean"
        return True, None
    
    def _validate_email(self, value, _):
        """Validate email format"""
        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        if not re.match(pattern, value):
            return False, "Invalid email format"
        return True, None
    
    def _validate_url(self, value, _):
        """Validate URL format"""
        pattern = r'^https?://[^\s]+$'
        if not re.match(pattern, value):
            return False, "Invalid URL format"
        return True, None
    
    def _validate_min_length(self, value, min_len):
        """Validate minimum length"""
        if isinstance(value, str) and len(value) < min_len:
            return False, f"Must be at least {min_len} characters"
        return True, None
    
    def _validate_max_length(self, value, max_len):
        """Validate maximum length"""
        if isinstance(value, str) and len(value) > max_len:
            return False, f"Must be at most {max_len} characters"
        return True, None
    
    def _validate_min_value(self, value, min_val):
        """Validate minimum value"""
        if isinstance(value, (int, float)) and value < min_val:
            return False, f"Must be at least {min_val}"
        return True, None
    
    def _validate_max_value(self, value, max_val):
        """Validate maximum value"""
        if isinstance(value, (int, float)) and value > max_val:
            return False, f"Must be at most {max_val}"
        return True, None
    
    def _validate_pattern(self, value, pattern):
        """Validate against regex pattern"""
        if isinstance(value, str) and not re.match(pattern, value):
            return False, f"Does not match required pattern"
        return True, None
    
    def _validate_in_list(self, value, allowed_values):
        """Validate value is in allowed list"""
        if value not in allowed_values:
            return False, f"Must be one of: {', '.join(allowed_values)}"
        return True, None
    
    def _validate_date(self, value, date_format=None):
        """Validate date format"""
        fmt = date_format or '%Y-%m-%d'
        try:
            datetime.strptime(value, fmt)
            return True, None
        except ValueError:
            return False, f"Invalid date format (expected {fmt})"
    
    def _validate_datetime(self, value, date_format=None):
        """Validate datetime format"""
        fmt = date_format or '%Y-%m-%dT%H:%M:%S'
        try:
            datetime.strptime(value, fmt)
            return True, None
        except ValueError:
            return False, f"Invalid datetime format (expected {fmt})"
    
    def _validate_uuid(self, value, _):
        """Validate UUID format"""
        pattern = r'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'
        if not re.match(pattern, value, re.IGNORECASE):
            return False, "Invalid UUID format"
        return True, None
    
    def _validate_json(self, value, _):
        """Validate JSON format"""
        try:
            json.loads(value)
            return True, None
        except (json.JSONDecodeError, TypeError):
            return False, "Invalid JSON format"
    
    def _sanitize_html(self, value, allowed_tags=None):
        """Sanitize HTML content"""
        if not isinstance(value, str):
            return True, value
        
        # Remove script tags and other dangerous content
        cleaned = re.sub(r'<script[^>]*>.*?</script>', '', value, flags=re.DOTALL | re.IGNORECASE)
        cleaned = re.sub(r'<iframe[^>]*>.*?</iframe>', '', cleaned, flags=re.DOTALL | re.IGNORECASE)
        cleaned = re.sub(r'javascript:', '', cleaned, flags=re.IGNORECASE)
        
        return True, cleaned
    
    def _sanitize_sql(self, value, _):
        """Sanitize SQL input"""
        if not isinstance(value, str):
            return True, value
        
        # Remove common SQL injection patterns
        dangerous = ['DROP TABLE', 'DELETE FROM', 'INSERT INTO', 'UPDATE ', 'UNION SELECT', '--', ';']
        cleaned = value
        for pattern in dangerous:
            cleaned = cleaned.replace(pattern, '')
        
        return True, cleaned
    
    def get_rules(self, endpoint: str) -> Dict:
        """Get rules for endpoint"""
        return self.rules.get(endpoint, {})
    
    def remove_rules(self, endpoint: str) -> bool:
        """Remove rules for endpoint"""
        if endpoint in self.rules:
            del self.rules[endpoint]
            return True
        return False


# Example validation rules for common endpoints
DEFAULT_VALIDATION_RULES = {
    "api_chat": {
        "message": {
            "required": True,
            "type": "string",
            "min_length": 1,
            "max_length": 5000,
            "sanitize_html": True,
            "sanitize_sql": True
        },
        "user_id": {
            "type": "string",
            "max_length": 100
        },
        "conversation_id": {
            "type": "string",
            "uuid": True
        }
    },
    "api_auth_login": {
        "username": {
            "required": True,
            "type": "string",
            "min_length": 3,
            "max_length": 50,
            "pattern": r'^[a-zA-Z0-9_]+$'
        },
        "password": {
            "required": True,
            "type": "string",
            "min_length": 8,
            "max_length": 128
        }
    },
    "api_users_create": {
        "username": {
            "required": True,
            "type": "string",
            "min_length": 3,
            "max_length": 50,
            "pattern": r'^[a-zA-Z0-9_]+$'
        },
        "password": {
            "required": True,
            "type": "string",
            "min_length": 8,
            "max_length": 128
        },
        "email": {
            "type": "string",
            "email": True,
            "max_length": 255
        },
        "role": {
            "type": "string",
            "in_list": ["user", "admin", "moderator"]
        }
    },
    "api_memory_search": {
        "query": {
            "required": True,
            "type": "string",
            "min_length": 1,
            "max_length": 500,
            "sanitize_sql": True
        },
        "limit": {
            "type": "integer",
            "min_value": 1,
            "max_value": 100
        }
    },
    "api_conversations": {
        "limit": {
            "type": "integer",
            "min_value": 1,
            "max_value": 100
        },
        "offset": {
            "type": "integer",
            "min_value": 0
        }
    }
}