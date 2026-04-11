#!/usr/bin/env python3
"""
Message Output - Handles text output/display
"""

from typing import Optional
import sys
import time
from utils.logger import get_logger


class MessageOutput:
    """Handles text output to various destinations"""
    
    def __init__(self, config: Optional[dict] = None):
        """
        Initialize Message Output handler
        
        Args:
            config: Optional configuration dictionary
        """
        self.config = config or {}
        self.logger = get_logger()
        
        # Output settings
        self.delay = self.config.get("delay_between_chars", 0.02)
        self.use_typewriter = self.config.get("typewriter_effect", False)
        
    def display(self, text: str, use_typewriter: Optional[bool] = None):
        """
        Display text to console
        
        Args:
            text: Text to display
            use_typewriter: Override typewriter effect setting
        """
        if not text:
            return
        
        # Determine if we should use typewriter effect
        should_type = use_typewriter if use_typewriter is not None else self.use_typewriter
        
        if should_type and len(text) < 500:
            # Typewriter effect
            self._typewriter_output(text)
        else:
            # Direct output
            print(text)
        
        self.logger.debug(f"Displayed output: {text[:50]}...")
    
    def _typewriter_output(self, text: str):
        """
        Output text with typewriter effect
        
        Args:
            text: Text to output with effect
        """
        try:
            for char in text:
                sys.stdout.write(char)
                sys.stdout.flush()
                time.sleep(self.delay)
            print()  # New line at the end
        except Exception as e:
            # Fallback to regular output if typewriter fails
            self.logger.warning(f"Typewriter effect failed: {e}")
            print(text)
    
    def format_response(self, text: str, style: str = "plain") -> str:
        """
        Format response text with style
        
        Args:
            text: Text to format
            style: Style to apply (plain, bold, italic, etc.)
            
        Returns:
            Formatted text
        """
        if style == "plain":
            return text
        
        # ANSI color codes for terminal styling
        styles = {
            "bold": "\033[1m",
            "dim": "\033[2m",
            "italic": "\033[3m",
            "underline": "\033[4m",
            "reset": "\033[0m",
        }
        
        colors = {
            "red": "\033[91m",
            "green": "\033[92m",
            "yellow": "\033[93m",
            "blue": "\033[94m",
            "magenta": "\033[95m",
            "cyan": "\033[96m",
            "white": "\033[97m",
        }
        
        # Apply style
        formatted = text
        if style in styles:
            formatted = f"{styles[style]}{text}{styles['reset']}"
        elif style in colors:
            formatted = f"{colors[style]}{text}{styles['reset']}"
        
        return formatted
    
    def display_with_prefix(self, prefix: str, text: str, prefix_color: str = "cyan"):
        """
        Display text with a colored prefix
        
        Args:
            prefix: Prefix to display
            text: Text to display
            prefix_color: Color for the prefix
        """
        colored_prefix = self.format_response(prefix, prefix_color)
        print(f"{colored_prefix} {text}")
    
    def clear_screen(self):
        """Clear the console screen"""
        import os
        os.system('cls' if os.name == 'nt' else 'clear')
    
    def display_error(self, text: str):
        """
        Display an error message
        
        Args:
            text: Error text to display
        """
        self.display_with_prefix("ERROR:", text, "red")
    
    def display_warning(self, text: str):
        """
        Display a warning message
        
        Args:
            text: Warning text to display
        """
        self.display_with_prefix("WARNING:", text, "yellow")
    
    def display_success(self, text: str):
        """
        Display a success message
        
        Args:
            text: Success text to display
        """
        self.display_with_prefix("SUCCESS:", text, "green")
    
    def display_info(self, text: str):
        """
        Display an info message
        
        Args:
            text: Info text to display
        """
        self.display_with_prefix("INFO:", text, "blue")