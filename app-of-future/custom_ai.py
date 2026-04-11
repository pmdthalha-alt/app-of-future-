"""
ARIA Custom AI Engine - Self-contained, no external servers needed!
"""

import json
import re
import random
from datetime import datetime
from typing import Dict, Any, Optional


class AriaAI:
    """Custom AI engine that works WITHOUT Ollama or LM Studio"""

    def __init__(self):
        self.name = "ARIA"
        self.user_name = "Mohammed"
        self.agent_enabled = True

        # Custom response patterns
        self.emergency_keywords = [
            "emergency",
            "urgent",
            "help",
            "accident",
            "hospital",
            "police",
            "fire",
            "danger",
            "911",
            "dying",
            "bleeding",
            "heart attack",
            "unconscious",
            "can't breathe",
        ]

        self.spam_keywords = [
            "irs",
            "warrant",
            "lottery",
            "winner",
            "click here",
            "free money",
            "discount",
            "act now",
            "limited time",
            "congratulations",
            "you won",
            "claim prize",
            "bitcoin",
            "crypto",
            "investment",
            "make money fast",
        ]

        self.vip_names = [
            "mom",
            "dad",
            "family",
            "wife",
            "husband",
            "boss",
            "sarah",
            "john",
        ]

        # Greetings
        self.greetings = [
            "Hello, this is ARIA, the AI assistant for {user}. How may I help you?",
            "Hi, this is {agent}. {user} is currently unavailable. How can I assist you?",
            "Hello, you've reached {user}'s AI assistant. Please state your name and purpose.",
        ]

        # Professional responses
        self.not_available = [
            "{user} is not available right now. May I take a message?",
            "{user} is currently away. Would you like to leave a message?",
            "{user} cannot come to the phone right now. Please let me know what this is regarding.",
        ]

        self.take_message_responses = [
            "I've noted your message. {user} will get back to you shortly.",
            "Your message has been saved. {user} will contact you soon.",
            "I'll make sure {user} receives your message.",
        ]

        self.blocked_responses = [
            "This number is not approved for live calls. Goodbye.",
            "Sorry, your call cannot be completed at this time.",
            "This number is not accepting calls at the moment.",
        ]

    def set_user_name(self, name: str):
        self.user_name = name

    def set_agent_name(self, name: str):
        self.name = name

    def detect_emergency(self, text: str) -> bool:
        text = text.lower()
        return any(keyword in text for keyword in self.emergency_keywords)

    def detect_spam(self, text: str) -> bool:
        text = text.lower()
        return any(keyword in text for keyword in self.spam_keywords)

    def detect_vip(self, text: str) -> bool:
        text = text.lower()
        return any(name in text for name in self.vip_names)

    def process_call(
        self, caller_input: str, known_caller: bool = False, caller_name: str = ""
    ) -> Dict[str, Any]:
        """Process a call screening scenario"""

        text = caller_input.lower().strip()

        # Check for emergency
        if self.detect_emergency(caller_input):
            return {
                "reply": "I understand this is an emergency. I'm marking this as urgent and connecting you immediately. Please hold.",
                "action": "take_message",
                "summary": f"EMERGENCY call from {caller_name or caller_input}. Immediate attention required.",
                "classification": "urgent",
                "is_emergency": True,
                "is_spam": False,
                "caller_intent": "emergency assistance",
                "should_block": False,
            }

        # Check for spam
        if self.detect_spam(caller_input):
            return {
                "reply": "Goodbye.",
                "action": "block",
                "summary": "Spam call detected and blocked.",
                "classification": "spam",
                "is_emergency": False,
                "is_spam": True,
                "caller_intent": "spam/scam",
                "should_block": True,
            }

        # Unknown caller
        if not known_caller:
            return {
                "reply": random.choice(self.greetings).format(
                    agent=self.name, user=self.user_name
                ),
                "action": "continue",
                "summary": f"New caller: {caller_input[:50]}",
                "classification": "normal",
                "is_emergency": False,
                "is_spam": False,
                "caller_intent": "general inquiry",
                "should_block": False,
            }

        # Known caller (VIP or regular)
        if caller_name:
            if self.detect_vip(caller_name):
                return {
                    "reply": f"I see it's you, {caller_name}. Let me connect you to {self.user_name} right away.",
                    "action": "continue",
                    "summary": f"VIP caller {caller_name} needs {self.user_name}.",
                    "classification": "vip",
                    "is_emergency": False,
                    "is_spam": False,
                    "caller_intent": "personal call",
                    "should_block": False,
                }

        # Regular known caller
        return {
            "reply": f"Hi {caller_name or 'there'}, {self.user_name} is not available. Can I take a message?",
            "action": "take_message",
            "summary": f"Message request from {caller_name or 'contact'}.",
            "classification": "normal",
            "is_emergency": False,
            "is_spam": False,
            "caller_intent": "message",
            "should_block": False,
        }

    def process_sms(
        self,
        sender: str,
        message: str,
        known_sender: bool = False,
        sender_name: str = "",
    ) -> Dict[str, Any]:
        """Process an SMS message"""

        text = message.lower().strip()

        # Check for emergency
        if self.detect_emergency(message):
            return {
                "reply": "I've marked this as urgent and saved it for immediate review.",
                "action": "end",
                "summary": f"URGENT SMS from {sender_name or sender}.",
                "classification": "urgent",
                "is_emergency": True,
                "is_spam": False,
                "should_block": False,
            }

        # Check for spam
        if self.detect_spam(message):
            return {
                "reply": "",
                "action": "ignore",
                "summary": "Spam SMS blocked.",
                "classification": "spam",
                "is_emergency": False,
                "is_spam": True,
                "should_block": True,
            }

        # Unknown sender
        if not known_sender:
            return {
                "reply": f"Message received. {self.user_name} will respond when available.",
                "action": "end",
                "summary": f"New SMS from unknown number: {message[:30]}...",
                "classification": "normal",
                "is_emergency": False,
                "is_spam": False,
                "should_block": False,
            }

        # Known sender
        return {
            "reply": f"Message received from {sender_name or sender}. I'll make sure {self.user_name} sees it.",
            "action": "end",
            "summary": f"SMS from {sender_name or sender}: {message[:50]}...",
            "classification": "normal",
            "is_emergency": False,
            "is_spam": False,
            "should_block": False,
        }

    def process_command(self, command: str) -> Dict[str, Any]:
        """Process dashboard commands"""

        cmd = command.lower().strip()

        # Turn on/off commands
        if "turn on" in cmd and "agent" in cmd:
            self.agent_enabled = True
            return {
                "reply": f"{self.name} is now ENABLED. All calls and messages will be handled.",
                "action": "end",
                "summary": "Agent turned ON",
                "classification": "normal",
                "is_emergency": False,
                "is_spam": False,
                "should_block": False,
            }

        if "turn off" in cmd and "agent" in cmd:
            self.agent_enabled = False
            return {
                "reply": f"{self.name} is now DISABLED. Direct calls will ring through.",
                "action": "end",
                "summary": "Agent turned OFF",
                "classification": "normal",
                "is_emergency": False,
                "is_spam": False,
                "should_block": False,
            }

        # Status query
        if "status" in cmd:
            return {
                "reply": f"{self.name} is {'ONLINE' if self.agent_enabled else 'OFFLINE'}. Ready to assist.",
                "action": "end",
                "summary": f"Status: {'enabled' if self.agent_enabled else 'disabled'}",
                "classification": "normal",
                "is_emergency": False,
                "is_spam": False,
                "should_block": False,
            }

        # Who am I query
        if "who am i" in cmd:
            return {
                "reply": f"You are {self.user_name}. I'm your personal AI assistant named {self.name}.",
                "action": "end",
                "summary": "Identity query",
                "classification": "normal",
                "is_emergency": False,
                "is_spam": False,
                "should_block": False,
            }

        # Activity summary
        if "activity" in cmd or "summary" in cmd:
            return {
                "reply": "Recent activity: 0 calls, 0 messages. System is running normally.",
                "action": "end",
                "summary": "Activity query",
                "classification": "normal",
                "is_emergency": False,
                "is_spam": False,
                "should_block": False,
            }

        # Help
        if "help" in cmd:
            return {
                "reply": "Commands: turn on agent, turn off agent, status, who am I, activity summary",
                "action": "end",
                "summary": "Help requested",
                "classification": "normal",
                "is_emergency": False,
                "is_spam": False,
                "should_block": False,
            }

        # Default
        return {
            "reply": f"I'm {self.name}, your AI assistant. Say 'help' for available commands.",
            "action": "end",
            "summary": "General query",
            "classification": "normal",
            "is_emergency": False,
            "is_spam": False,
            "should_block": False,
        }

    def process(
        self,
        message: str,
        interaction_type: str = "command",
        known_contact: bool = False,
        contact_name: str = "",
    ) -> Dict[str, Any]:
        """Main processing function - routes to appropriate handler"""

        if interaction_type == "call":
            return self.process_call(message, known_contact, contact_name)
        elif interaction_type == "sms":
            return self.process_sms(message, message, known_contact, contact_name)
        else:
            return self.process_command(message)


# Global AI instance
aria_ai = AriaAI()


def get_ai_response(
    message: str,
    interaction_type: str = "command",
    known_contact: bool = False,
    contact_name: str = "",
    user_name: str = "Mohammed",
    agent_name: str = "ARIA",
) -> Dict[str, Any]:
    """Get AI response - main function called from Flask"""

    aria_ai.set_user_name(user_name)
    aria_ai.set_agent_name(agent_name)

    return aria_ai.process(message, interaction_type, known_contact, contact_name)
