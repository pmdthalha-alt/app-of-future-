#!/usr/bin/env python3
"""
Model Loader - Handles loading and inference for local AI models
"""

from typing import Dict, Any, Optional
from pathlib import Path
from utils.logger import get_logger


class ModelLoader:
    """Loads and manages AI model for text generation"""
    
    def __init__(self, config: Dict[str, Any]):
        """
        Initialize Model Loader
        
        Args:
            config: Model configuration dictionary
        """
        self.config = config
        self.logger = get_logger()
        
        self.model_path = Path(config.get("path", "./models/weights"))
        self.tokenizer_path = Path(config.get("tokenizer_path", "./models/tokenizer"))
        
        # Model parameters
        self.max_length = config.get("max_length", 512)
        self.temperature = config.get("temperature", 0.7)
        self.top_p = config.get("top_p", 0.9)
        self.top_k = config.get("top_k", 50)
        
        # Model instance (lazy loaded)
        self.model = None
        self.tokenizer = None
        self.is_loaded = False
        
        # Fallback mode (uses simple responses when model not available)
        self.fallback_mode = False
        
        self.logger.info(f"Model Loader initialized with path: {self.model_path}")
    
    def load(self) -> bool:
        """
        Load the model and tokenizer
        
        Returns:
            True if loaded successfully, False otherwise
        """
        if self.is_loaded:
            return True
        
        try:
            # Try to load using transformers library
            self._load_transformers_model()
        except ImportError as e:
            self.logger.warning(f"Could not load transformers model: {e}")
            self._setup_fallback_mode()
        except Exception as e:
            self.logger.error(f"Error loading model: {e}")
            self._setup_fallback_mode()
        
        return self.is_loaded
    
    def _load_transformers_model(self):
        """Attempt to load model using transformers library"""
        try:
            import torch  # type: ignore[import-not-found]
            from transformers import AutoModelForCausalLM, AutoTokenizer  # type: ignore[import-not-found]
            
            # Check if model path exists
            if not self.model_path.exists():
                self.logger.warning(f"Model path does not exist: {self.model_path}")
                self.logger.info("Will use fallback mode with simple responses")
                self._setup_fallback_mode()
                return
            
            self.logger.info(f"Loading model from: {self.model_path}")
            
            # Load tokenizer
            if self.tokenizer_path.exists():
                self.tokenizer = AutoTokenizer.from_pretrained(str(self.tokenizer_path))
            else:
                # Try to load from model path
                self.tokenizer = AutoTokenizer.from_pretrained(str(self.model_path))
            
            # Load model
            self.model = AutoModelForCausalLM.from_pretrained(
                str(self.model_path),
                torch_dtype=torch.float32,
                device_map="auto" if torch.cuda.is_available() else None,
                low_cpu_mem_usage=True
            )
            
            self.is_loaded = True
            self.logger.info("Model loaded successfully")
            
        except ImportError:
            raise ImportError("transformers library not installed. Run: pip install transformers torch")
    
    def _setup_fallback_mode(self):
        """Setup fallback mode for when model is not available"""
        self.fallback_mode = True
        self.is_loaded = True  # Still mark as loaded but in fallback mode
        self.logger.info("Running in fallback mode - responses will be simulated")
    
    def generate(self, prompt: str, config: Optional[Dict] = None) -> str:
        """
        Generate a response from the model
        
        Args:
            prompt: Input prompt
            config: Optional configuration overrides
            
        Returns:
            Generated response text
        """
        if not self.is_loaded:
            self.load()
        
        if self.fallback_mode:
            return self._generate_fallback(prompt)
        
        try:
            return self._generate_with_model(prompt, config)
        except Exception as e:
            self.logger.error(f"Error during generation: {e}")
            return self._generate_fallback(prompt)
    
    def _generate_with_model(self, prompt: str, config: Optional[Dict] = None) -> str:
        """
        Generate using the loaded model
        
        Args:
            prompt: Input prompt
            config: Optional configuration overrides
            
        Returns:
            Generated response text
        """
        import torch  # type: ignore[import-not-found]
        
        # Get config values
        max_length = config.get("max_length", self.max_length) if config else self.max_length
        temperature = config.get("temperature", self.temperature) if config else self.temperature
        top_p = config.get("top_p", self.top_p) if config else self.top_p
        top_k = config.get("top_k", self.top_k) if config else self.top_k
        
        # Tokenize input
        inputs = self.tokenizer(prompt, return_tensors="pt", truncation=True, max_length=max_length)
        
        # Move to appropriate device
        if hasattr(self.model, "device"):
            inputs = {k: v.to(self.model.device) for k, v in inputs.items()}
        
        # Generate
        with torch.no_grad():
            outputs = self.model.generate(
                **inputs,
                max_new_tokens=100,
                temperature=temperature,
                top_p=top_p,
                top_k=top_k,
                do_sample=True,
                pad_token_id=self.tokenizer.eos_token_id,
                eos_token_id=self.tokenizer.eos_token_id,
            )
        
        # Decode output
        response = self.tokenizer.decode(outputs[0], skip_special_tokens=True)
        
        # Remove the prompt from the response
        if response.startswith(prompt):
            response = response[len(prompt):]
        
        return response.strip()
    
    def _generate_fallback(self, prompt: str) -> str:
        """
        Generate a simple fallback response when model is not available
        
        Args:
            prompt: Input prompt
            
        Returns:
            Simple response text
        """
        import random
        
        # Simple keyword-based responses
        prompt_lower = prompt.lower()
        
        responses = {
            "hello": ["Hey!", "Hi there!", "What's up?"],
            "hi": ["Hey!", "Hello!", "Sup?"],
            "how are you": ["I'm good, you?", "Doing great!", "Chillin'"],
            "what's up": ["Not much, you?", "Just hanging out", "Same old"],
            "bye": ["Later!", "See ya!", "Take care!"],
            "thanks": ["No prob!", "Anytime!", "Sure thing!"],
            "thank you": ["No problem!", "You're welcome!", "All good!"],
            "help": ["What do you need?", "I got you, what's up?", "Sure, what's the deal?"],
            "who are you": ["I'm your AI buddy", "Just a chill AI", "Your digital homie"],
            "what is your name": ["I'm Aria", "Call me Aria", "I go by Aria"],
        }
        
        # Check for matching responses
        for key, options in responses.items():
            if key in prompt_lower:
                return random.choice(options)
        
        # Default responses for unmatched input
        default_responses = [
            "Interesting... tell me more.",
            "Got it.",
            "I see what you're saying.",
            "That's cool.",
            "Hmm, that's something.",
            "Yeah, I feel that.",
            "For sure.",
            "Makes sense.",
        ]
        
        return random.choice(default_responses)
    
    def unload(self):
        """Unload the model from memory"""
        if self.model is not None:
            del self.model
            self.model = None
        
        if self.tokenizer is not None:
            del self.tokenizer
            self.tokenizer = None
        
        self.is_loaded = False
        self.logger.info("Model unloaded")
    
    def get_model_info(self) -> Dict:
        """
        Get information about the loaded model
        
        Returns:
            Dictionary with model information
        """
        info = {
            "model_path": str(self.model_path),
            "tokenizer_path": str(self.tokenizer_path),
            "is_loaded": self.is_loaded,
            "fallback_mode": self.fallback_mode,
            "parameters": {
                "max_length": self.max_length,
                "temperature": self.temperature,
                "top_p": self.top_p,
                "top_k": self.top_k,
            }
        }
        
        # Add device info if model is loaded
        if self.model is not None and hasattr(self.model, "device"):
            info["device"] = str(self.model.device)
        
        return info