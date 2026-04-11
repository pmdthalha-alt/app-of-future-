#!/usr/bin/env python3
"""
Brain - Main AI logic module
Takes input and returns responses using personality, memory, and model.
"""

from typing import Optional, Dict, Any
from pathlib import Path

from models.model_loader import ModelLoader
from core.decision_engine import DecisionEngine
from utils.logger import get_logger
from utils.cleaner import TextCleaner


class Brain:
    """Main AI brain that processes input and generates responses"""
    
    def __init__(self, model_config: Dict[str, Any], personality, memory_manager):
        """
        Initialize the Brain
        
        Args:
            model_config: Configuration for the AI model
            personality: PersonalityLoader instance
            memory_manager: MemoryManager instance
        """
        self.model_config = model_config
        self.personality = personality
        self.memory = memory_manager
        self.decision_engine = DecisionEngine(personality)
        self.cleaner = TextCleaner()
        self.logger = get_logger()
        
        # Initialize the model loader
        self.model = ModelLoader(model_config)
        self.model.load()
        
        self.logger.info("Brain initialized successfully")
    
    def process(self, user_input: str, context: Optional[Dict] = None) -> Optional[str]:
        """
        Process user input and generate a response
        
        Args:
            user_input: Raw user input text
            context: Optional context dictionary with metadata
            
        Returns:
            Generated response string, or None if no response should be given
        """
        # Clean the input
        cleaned_input = self.cleaner.clean_input(user_input)
        
        if not cleaned_input:
            self.logger.debug("Empty input after cleaning")
            return None
        
        # Check if we should respond
        if not self.decision_engine.should_respond(cleaned_input):
            self.logger.debug("Decision engine decided not to respond")
            return None
        
        # Get conversation history for context
        conversation_history = self.memory.get_recent_conversations(limit=5)
        
        # Build the full prompt with personality and context
        prompt = self._build_prompt(cleaned_input, conversation_history, context)
        
        # Generate response using the model
        response = self.model.generate(prompt, self.model_config)
        
        # Apply personality styling to response
        response = self.personality.apply_style(response)
        
        # Clean the output
        response = self.cleaner.clean_output(response)
        
        # Check response length constraints
        response = self._adjust_response_length(response)
        
        # Save to memory
        self.memory.add_conversation(user_input, response)
        
        self.logger.info(f"Generated response: {response[:50]}...")
        
        return response
    
    def _build_prompt(self, user_input: str, conversation_history: list, context: Optional[Dict]) -> str:
        """
        Build the full prompt for the model
        
        Args:
            user_input: Cleaned user input
            conversation_history: Recent conversation history
            context: Additional context
            
        Returns:
            Formatted prompt string
        """
        # Start with personality context
        prompt = self.personality.get_system_prompt()
        
        # Add conversation history
        if conversation_history:
            prompt += "\n\nPrevious conversation:\n"
            for conv in conversation_history:
                prompt += f"User: {conv['user']}\n"
                prompt += f"Assistant: {conv['assistant']}\n"
        
        # Add current input
        prompt += f"\nUser: {user_input}\n"
        prompt += "Assistant:"
        
        return prompt
    
    def _adjust_response_length(self, response: str) -> str:
        """
        Adjust response to fit within configured length constraints
        
        Args:
            response: Generated response
            
        Returns:
            Adjusted response
        """
        max_length = self.model_config.get("max_length", 200)
        min_length = self.model_config.get("min_length", 10)
        
        if len(response) > max_length:
            # Try to cut at a sentence boundary
            truncated = response[:max_length]
            last_period = truncated.rfind(".")
            if last_period > min_length:
                response = truncated[:last_period + 1]
            else:
                response = truncated + "..."
        
        return response.strip()
    
    def think(self, text: str) -> str:
        """
        Internal thinking method - for debugging and analysis
        
        Args:
            text: Text to process
            
        Returns:
            Thinking output
        """
        self.logger.debug(f"Thinking about: {text}")
        return self.process(text)