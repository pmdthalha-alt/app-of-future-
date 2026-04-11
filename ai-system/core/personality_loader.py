#!/usr/bin/env python3
"""
Personality Loader - Loads and applies personality traits and rules
"""

from typing import List, Dict, Optional
from pathlib import Path
from utils.logger import get_logger


class PersonalityLoader:
    """Loads personality configuration and applies style to responses"""
    
    def __init__(self, personality_file: str, rules_file: str):
        """
        Initialize Personality Loader
        
        Args:
            personality_file: Path to personality.txt
            rules_file: Path to rules.txt
        """
        self.personality_file = Path(personality_file)
        self.rules_file = Path(rules_file)
        self.logger = get_logger()
        
        # Load personality and rules
        self.personality_traits = self._load_personality()
        self.rules = self._load_rules()
        
        self.logger.info(f"Loaded personality with {len(self.personality_traits)} traits and {len(self.rules)} rules")
    
    def _load_personality(self) -> List[str]:
        """Load personality traits from file"""
        traits = []
        try:
            if self.personality_file.exists():
                with open(self.personality_file, "r") as f:
                    for line in f:
                        line = line.strip()
                        if line and not line.startswith("#"):
                            traits.append(line)
        except IOError as e:
            self.logger.warning(f"Could not load personality file: {e}")
        
        # Default personality if file not found or empty
        if not traits:
            traits = [
                "Talk like a teenager.",
                "Be chill.",
                "Use short messages.",
                "Sometimes use slang.",
                "Do not sound like AI."
            ]
            self.logger.info("Using default personality traits")
        
        return traits
    
    def _load_rules(self) -> List[Dict]:
        """Load rules from file"""
        rules = []
        try:
            if self.rules_file.exists():
                with open(self.rules_file, "r") as f:
                    for line in f:
                        line = line.strip()
                        if line and not line.startswith("#"):
                            rule = self._parse_rule(line)
                            if rule:
                                rules.append(rule)
        except IOError as e:
            self.logger.warning(f"Could not load rules file: {e}")
        
        # Default rules if file not found or empty
        if not rules:
            rules = [
                {"type": "ignore", "pattern": r"(?i)(spam|scam|buy now|click here)"},
                {"type": "tone", "value": "respectful"},
                {"type": "privacy", "value": "do_not_reveal_private_info"},
                {"type": "safety", "value": "no_harmful_content"},
            ]
            self.logger.info("Using default rules")
        
        return rules
    
    def _parse_rule(self, rule_text: str) -> Optional[Dict]:
        """
        Parse a rule from text
        
        Args:
            rule_text: Rule text to parse
            
        Returns:
            Parsed rule dictionary
        """
        rule_text_lower = rule_text.lower()
        
        # Parse different rule types
        if rule_text_lower.startswith("do not respond to spam") or "spam" in rule_text_lower:
            return {"type": "ignore", "pattern": r"(?i)(spam|scam|buy now|click here|free money)"}
        
        if rule_text_lower.startswith("be respectful"):
            return {"type": "tone", "value": "respectful"}
        
        if rule_text_lower.startswith("do not reveal private"):
            return {"type": "privacy", "value": "do_not_reveal_private_info"}
        
        if rule_text_lower.startswith("ignore"):
            # Extract pattern after "ignore"
            pattern = rule_text.split("ignore", 1)[-1].strip()
            if pattern:
                return {"type": "ignore", "pattern": f"(?i)({pattern})"}
        
        # Generic rule
        return {"type": "generic", "text": rule_text}
    
    def get_system_prompt(self) -> str:
        """
        Get the system prompt based on personality
        
        Returns:
            System prompt string
        """
        prompt = "You are an AI assistant with the following personality:\n"
        
        for trait in self.personality_traits:
            prompt += f"- {trait}\n"
        
        prompt += "\nRules to follow:\n"
        for rule in self.rules:
            if rule["type"] == "ignore":
                prompt += f"- Do not respond to: {rule.get('pattern', 'spam')}\n"
            elif rule["type"] == "tone":
                prompt += f"- Be {rule['value']}\n"
            elif rule["type"] == "privacy":
                prompt += f"- {rule['value'].replace('_', ' ').title()}\n"
            elif rule["type"] == "safety":
                prompt += f"- {rule['value'].replace('_', ' ').title()}\n"
            else:
                prompt += f"- {rule.get('text', '')}\n"
        
        return prompt
    
    def apply_style(self, text: str) -> str:
        """
        Apply personality styling to a response
        
        Args:
            text: Original response text
            
        Returns:
            Styled response text
        """
        # Apply styling based on personality traits
        styled_text = text
        
        # Check for specific traits and apply transformations
        for trait in self.personality_traits:
            trait_lower = trait.lower()
            
            if "teenager" in trait_lower or "chill" in trait_lower:
                styled_text = self._apply_casual_style(styled_text)
            
            if "short messages" in trait_lower:
                styled_text = self._shorten_response(styled_text)
            
            if "slang" in trait_lower:
                styled_text = self._add_slang(styled_text)
        
        return styled_text
    
    def _apply_casual_style(self, text: str) -> str:
        """Apply casual/teenager style to text"""
        # Lowercase common phrases
        casual_replacements = {
            "However": "But",
            "Therefore": "So",
            "Furthermore": "Plus",
            "Additionally": "Also",
            "I understand": "Got it",
            "I apologize": "Sorry",
            "Certainly": "Sure",
            "Indeed": "Yeah",
            "Hello": "Hey",
            "Goodbye": "Later",
        }
        
        for formal, casual in casual_replacements.items():
            text = text.replace(formal, casual)
        
        return text
    
    def _shorten_response(self, text: str) -> str:
        """Shorten response if needed"""
        # If text is too long, try to shorten it
        if len(text) > 100:
            sentences = text.split(".")
            if len(sentences) > 2:
                text = ".".join(sentences[:2]) + "."
        
        return text
    
    def _add_slang(self, text: str) -> str:
        """Add slang to response occasionally"""
        import random
        
        slang_words = ["lol", "tbh", "idk", "ngl", "fr", "rn", "imo", "btw"]
        
        # Only add slang 30% of the time
        if random.random() < 0.3:
            slang = random.choice(slang_words)
            # Add at the end or beginning
            if random.random() < 0.5:
                text = f"{slang.capitalize()}, {text}"
            else:
                text = f"{text} {slang}"
        
        return text
    
    def get_default_tone(self) -> str:
        """
        Get the default tone based on personality
        
        Returns:
            Default tone string
        """
        for trait in self.personality_traits:
            if "chill" in trait.lower() or "casual" in trait.lower():
                return "casual"
            if "formal" in trait.lower() or "professional" in trait.lower():
                return "serious"
            if "friendly" in trait.lower():
                return "playful"
        
        return "casual"
    
    def get_rules(self) -> List[Dict]:
        """Get all rules"""
        return self.rules
    
    def check_rule_violation(self, text: str) -> Optional[str]:
        """
        Check if text violates any rules
        
        Args:
            text: Text to check
            
        Returns:
            Violation description or None
        """
        import re
        
        for rule in self.rules:
            if rule["type"] == "ignore" and rule.get("pattern"):
                if re.search(rule["pattern"], text):
                    return f"Rule violation: matches ignore pattern '{rule['pattern']}'"
            
            if rule["type"] == "privacy":
                privacy_patterns = [
                    r"\b\d{3}[-.]?\d{4}\b",  # Phone numbers
                    r"\b\d{1,3}(\.\d{1,3}){3}\b",  # IP addresses
                    r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b",  # Emails
                ]
                for pattern in privacy_patterns:
                    if re.search(pattern, text):
                        return f"Rule violation: potential private information detected"
        
        return None