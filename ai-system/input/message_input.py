#!/usr/bin/env python3
"""
Message Input - Handles incoming text input
"""

from typing import Optional
from utils.logger import get_logger
from utils.cleaner import TextCleaner


class MessageInput:
    """Handles text input from various sources"""
    
    def __init__(self):
        """Initialize Message Input handler"""
        self.logger = get_logger()
        self.cleaner = TextCleaner()
    
    def get_input(self, prompt: str = "> ") -> Optional[str]:
        """
        Get text input from user via stdin
        
        Args:
            prompt: Prompt to display
            
        Returns:
            User input string or None on exit command
        """
        try:
            user_input = input(prompt).strip()
            
            # Check for exit commands
            if user_input.lower() in ['exit', 'quit', 'bye', 'q']:
                return None
            
            # Clean the input
            cleaned_input = self.cleaner.clean_input(user_input)
            
            if cleaned_input:
                self.logger.debug(f"Received input: {cleaned_input[:50]}...")
            
            return cleaned_input
            
        except EOFError:
            # Handle Ctrl+D or pipe closure
            return None
        except KeyboardInterrupt:
            # Handle Ctrl+C
            print("\n")
            return None
    
    def process_text(self, text: str) -> Optional[str]:
        """
        Process raw text input
        
        Args:
            text: Raw text input
            
        Returns:
            Cleaned text or None if invalid
        """
        if not text or not text.strip():
            return None
        
        return self.cleaner.clean_input(text)
    
    def validate_input(self, text: str) -> bool:
        """
        Validate if input is acceptable
        
        Args:
            text: Input text to validate
            
        Returns:
            True if valid, False otherwise
        """
        if not text or not text.strip():
            return False
        
        # Check for excessively long input
        if len(text) > 1000:
            self.logger.warning("Input too long")
            return False
        
        return True