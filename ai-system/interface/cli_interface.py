#!/usr/bin/env python3
"""
CLI Interface - Terminal-based chat interface
"""

from typing import Optional, Dict, Any
from utils.logger import get_logger
from utils.helpers import format_timestamp
from input.message_input import MessageInput
from output.message_output import MessageOutput
from voice.voice_input import VoiceInput  # type: ignore[import-not-found]
from voice.voice_output import VoiceOutput  # type: ignore[import-not-found]


class CLIInterface:
    """Command-line interface for the AI system"""
    
    def __init__(self, brain, config: Dict[str, Any]):
        """
        Initialize CLI Interface
        
        Args:
            brain: Brain instance for processing
            config: Configuration dictionary
        """
        self.brain = brain
        self.config = config
        self.logger = get_logger()
        
        # Input/output handlers
        self.text_input = MessageInput()
        self.text_output = MessageOutput(config.get("response", {}))
        
        # Voice handlers (optional)
        voice_config = config.get("voice", {})
        self.voice_enabled = voice_config.get("enabled", False)
        
        if self.voice_enabled:
            self.voice_input = VoiceInput(voice_config)
            self.voice_output = VoiceOutput(voice_config)
        else:
            self.voice_input = None
            self.voice_output = None
        
        # State
        self.running = False
        self.username = "User"
        
        self.logger.info("CLI Interface initialized")
    
    def run(self):
        """Run the CLI interface"""
        self.running = True
        
        # Display welcome message
        self._display_welcome()
        
        while self.running:
            try:
                # Get user input
                user_input = self._get_user_input()
                
                if user_input is None:
                    # Exit command
                    break
                
                if not user_input.strip():
                    continue
                
                # Check for special commands
                if self._handle_command(user_input):
                    continue
                
                # Process the input
                response = self.brain.process(user_input)
                
                if response:
                    # Display response
                    self._display_response(response)
                    
                    # Optionally speak response
                    if self.voice_enabled and self.voice_output:
                        self.voice_output.speak(response)
                
            except KeyboardInterrupt:
                print("\n")
                self._display_goodbye()
                break
            except Exception as e:
                self.logger.error(f"Error in CLI loop: {e}")
                self.text_output.display_error("An error occurred. Please try again.")
        
        self._cleanup()
    
    def _display_welcome(self):
        """Display welcome message"""
        print("\n" + "=" * 50)
        print("  AI System - CLI Interface")
        print("  Type 'help' for commands, 'exit' to quit")
        print("=" * 50 + "\n")
        
        # Greeting from the AI
        greeting = self.brain.process("hello")
        if greeting:
            self.text_output.display(greeting)
    
    def _display_goodbye(self):
        """Display goodbye message"""
        goodbye = self.brain.process("goodbye")
        if goodbye:
            self.text_output.display(goodbye)
        else:
            print("Later! Have a good one!")
    
    def _get_user_input(self) -> Optional[str]:
        """
        Get input from user
        
        Returns:
            User input string or None to exit
        """
        # Show prompt with timestamp
        timestamp = format_timestamp(format_str="%H:%M")
        prompt = f"[{timestamp}] {self.username}: "
        
        return self.text_input.get_input(prompt)
    
    def _display_response(self, response: str):
        """
        Display AI response
        
        Args:
            response: Response text to display
        """
        timestamp = format_timestamp(format_str="%H:%M")
        self.text_output.display_with_prefix(f"[{timestamp}] AI", response, "green")
    
    def _handle_command(self, text: str) -> bool:
        """
        Handle special commands
        
        Args:
            text: Input text
            
        Returns:
            True if text was a command, False otherwise
        """
        text_lower = text.strip().lower()
        
        if text_lower in ['exit', 'quit', 'bye', 'q']:
            self.running = False
            return True
        
        if text_lower == 'help':
            self._show_help()
            return True
        
        if text_lower == 'clear':
            self.text_output.clear_screen()
            return True
        
        if text_lower == 'voice on':
            if self.voice_input and self.voice_output:
                self.voice_enabled = True
                self.text_output.display_success("Voice mode enabled")
            else:
                self.text_output.display_warning("Voice not available")
            return True
        
        if text_lower == 'voice off':
            self.voice_enabled = False
            self.text_output.display_info("Voice mode disabled")
            return True
        
        if text_lower == 'voice test':
            if self.voice_enabled and self.voice_output:
                self.text_output.display_info("Testing voice output...")
                self.voice_output.speak("Hello, this is a voice test.")
            else:
                self.text_output.display_warning("Voice not enabled. Type 'voice on' first.")
            return True
        
        if text_lower.startswith('speak '):
            if self.voice_output:
                text_to_speak = text[6:].strip()
                self.voice_output.speak(text_to_speak)
            return True
        
        if text_lower == 'stats':
            self._show_stats()
            return True
        
        if text_lower == 'memory':
            self._show_memory_stats()
            return True
        
        return False
    
    def _show_help(self):
        """Display help information"""
        help_text = """
Available commands:
  help          - Show this help message
  clear         - Clear the screen
  exit/quit     - Exit the program
  voice on      - Enable voice mode
  voice off     - Disable voice mode
  voice test    - Test voice output
  speak <text>  - Speak the given text
  stats         - Show system statistics
  memory        - Show memory statistics
"""
        print(help_text)
    
    def _show_stats(self):
        """Display system statistics"""
        stats = self.brain.memory.get_stats()
        
        print("\n--- System Statistics ---")
        print(f"Total conversations: {stats['total_conversations']}")
        print(f"Memory categories: {stats['memory_categories']}")
        print(f"Total contacts: {stats['total_contacts']}")
        print("\nMemory details:")
        for category, count in stats['memory_details'].items():
            print(f"  {category}: {count}")
        print()
    
    def _show_memory_stats(self):
        """Display memory statistics"""
        stats = self.brain.memory.get_stats()
        
        print("\n--- Memory Statistics ---")
        print(f"Conversations stored: {stats['total_conversations']}")
        
        # Show recent conversations
        recent = self.brain.memory.get_recent_conversations(3)
        if recent:
            print("\nRecent conversations:")
            for conv in recent:
                print(f"  [{conv['timestamp']}]")
                print(f"    User: {conv['user'][:50]}...")
                print(f"    AI: {conv['assistant'][:50]}...")
        print()
    
    def _cleanup(self):
        """Clean up resources"""
        self.logger.info("Cleaning up CLI interface")
        
        if self.voice_output:
            self.voice_output.close()
        
        if self.voice_input:
            self.voice_input.close()
        
        self._display_goodbye()