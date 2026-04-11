#!/usr/bin/env python3
"""
Decision Engine - Decides how and whether to respond
Handles: reply vs ignore, response length, tone selection
"""

import re
from typing import Optional, Dict
from utils.logger import get_logger


class DecisionEngine:
    """Decides response behavior based on input and personality"""
    
    # Patterns that should be ignored
    IGNORE_PATTERNS = [
        r'^\s*$',  # Empty messages
        r'^\s*[.,!?;:]\s*$',  # Just punctuation
        r'^\s*(http|https|www)\S+',  # Pure URLs
        r'^\s*<[^>]+>\s*$',  # HTML tags
    ]
    
    # Spam indicators
    SPAM_PATTERNS = [
        r'(.)\1{10,}',  # Repeated characters (e.g., "aaaaaaaaaaa")
        r'(\w+\s*)\1{5,}',  # Repeated words
        r'[!@#$%^&*()]{10,}',  # Excessive special characters
    ]
    
    # Patterns indicating a question (should respond)
    QUESTION_PATTERNS = [
        r'\?$',
        r'^\s*(what|who|when|where|why|how|which|is|are|do|does|can|could|would|should)',
    ]
    
    # Patterns indicating short response is appropriate
    SHORT_RESPONSE_PATTERNS = [
        r'^\s*(hi|hello|hey|sup|yo|ok|okay|yes|no|yeah|yep|nah)',
        r'^\s*(thanks?|thx|bye|cya|later)',
        r'^\s*[A-Z][A-Z]?$',  # Short uppercase like "OK", "Y"
    ]
    
    def __init__(self, personality):
        """
        Initialize Decision Engine
        
        Args:
            personality: PersonalityLoader instance for tone rules
        """
        self.personality = personality
        self.logger = get_logger()
    
    def should_respond(self, text: str) -> bool:
        """
        Decide whether to respond to the input
        
        Args:
            text: Cleaned input text
            
        Returns:
            True if should respond, False if should ignore
        """
        text_lower = text.lower().strip()
        
        # Check ignore patterns
        for pattern in self.IGNORE_PATTERNS:
            if re.match(pattern, text_lower):
                self.logger.debug(f"Ignoring input matching pattern: {pattern}")
                return False
        
        # Check spam patterns
        for pattern in self.SPAM_PATTERNS:
            if re.search(pattern, text_lower):
                self.logger.debug(f"Ignoring spam-like input: {pattern}")
                return False
        
        # Check personality rules for ignoring
        if self.personality:
            rules = self.personality.get_rules()
            for rule in rules:
                if rule.get("ignore") and re.search(rule["ignore"], text_lower):
                    self.logger.debug(f"Ignoring based on personality rule: {rule}")
                    return False
        
        return True
    
    def get_response_type(self, text: str) -> str:
        """
        Determine the type of response needed
        
        Args:
            text: Cleaned input text
            
        Returns:
            Response type: 'short', 'medium', 'long'
        """
        text_lower = text.lower().strip()
        
        # Check for short response patterns
        for pattern in self.SHORT_RESPONSE_PATTERNS:
            if re.match(pattern, text_lower):
                return "short"
        
        # Check for questions - usually need more detailed response
        for pattern in self.QUESTION_PATTERNS:
            if re.search(pattern, text_lower):
                return "long"
        
        # Default to medium
        return "medium"
    
    def get_tone(self, text: str) -> str:
        """
        Determine the appropriate tone for the response
        
        Args:
            text: Cleaned input text
            
        Returns:
            Tone: 'casual', 'serious', 'playful', 'empathetic'
        """
        text_lower = text.lower().strip()
        
        # Detect emotional content
        if any(word in text_lower for word in ['sad', 'upset', 'cry', 'hurt', 'pain', 'sorry', 'loss']):
            return "empathetic"
        
        if any(word in text_lower for word in ['happy', 'great', 'awesome', 'excited', 'yay', 'love']):
            return "playful"
        
        if any(word in text_lower for word in ['help', 'how', 'what', 'explain', 'teach', 'learn']):
            return "serious"
        
        # Default based on personality
        if self.personality:
            return self.personality.get_default_tone()
        
        return "casual"
    
    def get_response_config(self, text: str) -> Dict:
        """
        Get full response configuration for the input
        
        Args:
            text: Cleaned input text
            
        Returns:
            Dictionary with response configuration
        """
        response_type = self.get_response_type(text)
        tone = self.get_tone(text)
        
        # Set max length based on response type
        length_map = {
            "short": 50,
            "medium": 150,
            "long": 300
        }
        
        config = {
            "should_respond": self.should_respond(text),
            "response_type": response_type,
            "tone": tone,
            "max_length": length_map.get(response_type, 150)
        }
        
        self.logger.debug(f"Response config: {config}")
        
        return config