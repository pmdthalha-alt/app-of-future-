#!/usr/bin/env python3
"""
Memory Manager - Handles saving and retrieving conversations and long-term memory
"""

import json
import os
from datetime import datetime
from typing import List, Dict, Optional, Any
from pathlib import Path
from utils.logger import get_logger


class MemoryManager:
    """Manages conversation history and long-term memory"""
    
    def __init__(self, config: Dict[str, Any]):
        """
        Initialize Memory Manager
        
        Args:
            config: Memory configuration dictionary
        """
        self.config = config
        self.logger = get_logger()
        
        # File paths
        self.conversation_file = Path(config.get("conversation_file", "./data/conversations.json"))
        self.memory_file = Path(config.get("memory_file", "./data/memory.json"))
        self.contacts_file = Path(config.get("contacts_file", "./data/contacts.json"))
        
        # Limits
        self.max_conversations = config.get("max_conversations", 1000)
        self.max_memory_entries = config.get("max_memory_entries", 500)
        
        # Ensure data directory exists
        self._ensure_data_dir()
        
        # Load existing data
        self.conversations = self._load_conversations()
        self.long_term_memory = self._load_memory()
        self.contacts = self._load_contacts()
        
        self.logger.info("Memory Manager initialized")
    
    def _ensure_data_dir(self):
        """Ensure the data directory exists"""
        for file_path in [self.conversation_file, self.memory_file, self.contacts_file]:
            file_path.parent.mkdir(parents=True, exist_ok=True)
    
    def _load_conversations(self) -> List[Dict]:
        """Load conversations from file"""
        try:
            if self.conversation_file.exists():
                with open(self.conversation_file, "r") as f:
                    data = json.load(f)
                    self.logger.info(f"Loaded {len(data)} conversations")
                    return data
        except (json.JSONDecodeError, IOError) as e:
            self.logger.warning(f"Could not load conversations: {e}")
        
        return []
    
    def _load_memory(self) -> Dict:
        """Load long-term memory from file"""
        try:
            if self.memory_file.exists():
                with open(self.memory_file, "r") as f:
                    data = json.load(f)
                    self.logger.info(f"Loaded long-term memory with {len(data)} entries")
                    return data
        except (json.JSONDecodeError, IOError) as e:
            self.logger.warning(f"Could not load memory: {e}")
        
        return {"friends": {}, "facts": {}, "preferences": {}, "events": []}
    
    def _load_contacts(self) -> Dict:
        """Load contacts from file"""
        try:
            if self.contacts_file.exists():
                with open(self.contacts_file, "r") as f:
                    data = json.load(f)
                    self.logger.info(f"Loaded {len(data)} contacts")
                    return data
        except (json.JSONDecodeError, IOError) as e:
            self.logger.warning(f"Could not load contacts: {e}")
        
        return {}
    
    def add_conversation(self, user_message: str, assistant_response: str, metadata: Optional[Dict] = None):
        """
        Add a new conversation entry
        
        Args:
            user_message: User's input message
            assistant_response: AI's response
            metadata: Optional metadata (timestamp, user_id, etc.)
        """
        entry = {
            "user": user_message,
            "assistant": assistant_response,
            "timestamp": datetime.now().isoformat(),
            "metadata": metadata or {}
        }
        
        self.conversations.append(entry)
        
        # Enforce limit
        if len(self.conversations) > self.max_conversations:
            self.conversations = self.conversations[-self.max_conversations:]
        
        # Save to file
        self._save_conversations()
        
        self.logger.debug(f"Added conversation: {user_message[:30]}...")
    
    def _save_conversations(self):
        """Save conversations to file"""
        try:
            with open(self.conversation_file, "w") as f:
                json.dump(self.conversations, f, indent=2)
        except IOError as e:
            self.logger.error(f"Could not save conversations: {e}")
    
    def get_recent_conversations(self, limit: int = 10) -> List[Dict]:
        """
        Get recent conversations
        
        Args:
            limit: Number of conversations to return
            
        Returns:
            List of conversation dictionaries
        """
        return self.conversations[-limit:]
    
    def get_conversations_by_date(self, date_str: str) -> List[Dict]:
        """
        Get conversations from a specific date
        
        Args:
            date_str: Date string in YYYY-MM-DD format
            
        Returns:
            List of conversations from that date
        """
        return [
            conv for conv in self.conversations 
            if conv["timestamp"].startswith(date_str)
        ]
    
    def save_memory(self, category: str, key: str, value: Any):
        """
        Save a piece of long-term memory
        
        Args:
            category: Memory category (friends, facts, preferences, events)
            key: Memory key
            value: Memory value
        """
        if category not in self.long_term_memory:
            self.long_term_memory[category] = {}
        
        if isinstance(self.long_term_memory[category], dict):
            self.long_term_memory[category][key] = value
        elif isinstance(self.long_term_memory[category], list):
            self.long_term_memory[category].append(value)
        
        # Enforce limit
        if category == "events" and len(self.long_term_memory[category]) > self.max_memory_entries:
            self.long_term_memory[category] = self.long_term_memory[category][-self.max_memory_entries:]
        
        self._save_memory()
        self.logger.debug(f"Saved memory: {category}.{key} = {value}")
    
    def _save_memory(self):
        """Save long-term memory to file"""
        try:
            with open(self.memory_file, "w") as f:
                json.dump(self.long_term_memory, f, indent=2)
        except IOError as e:
            self.logger.error(f"Could not save memory: {e}")
    
    def get_memory(self, category: str, key: Optional[str] = None) -> Any:
        """
        Retrieve from long-term memory
        
        Args:
            category: Memory category
            key: Optional specific key
            
        Returns:
            Memory value or None
        """
        if category not in self.long_term_memory:
            return None
        
        if key:
            return self.long_term_memory[category].get(key)
        
        return self.long_term_memory[category]
    
    def add_contact(self, name: str, info: Dict):
        """
        Add or update a contact
        
        Args:
            name: Contact name/identifier
            info: Contact information dictionary
        """
        self.contacts[name] = info
        self._save_contacts()
        self.logger.debug(f"Added contact: {name}")
    
    def _save_contacts(self):
        """Save contacts to file"""
        try:
            with open(self.contacts_file, "w") as f:
                json.dump(self.contacts, f, indent=2)
        except IOError as e:
            self.logger.error(f"Could not save contacts: {e}")
    
    def get_contact(self, name: str) -> Optional[Dict]:
        """
        Get contact information
        
        Args:
            name: Contact name/identifier
            
        Returns:
            Contact info or None
        """
        return self.contacts.get(name)
    
    def search_memory(self, query: str) -> List[Dict]:
        """
        Search through conversations and memory
        
        Args:
            query: Search query
            
        Returns:
            List of matching results
        """
        results = []
        query_lower = query.lower()
        
        # Search conversations
        for conv in self.conversations:
            if query_lower in conv["user"].lower() or query_lower in conv["assistant"].lower():
                results.append({"type": "conversation", "data": conv})
        
        # Search long-term memory
        for category, items in self.long_term_memory.items():
            if isinstance(items, dict):
                for key, value in items.items():
                    if query_lower in str(value).lower():
                        results.append({"type": f"memory.{category}", "data": {key: value}})
            elif isinstance(items, list):
                for item in items:
                    if query_lower in str(item).lower():
                        results.append({"type": f"memory.{category}", "data": item})
        
        return results
    
    def clear_conversations(self):
        """Clear all conversations"""
        self.conversations = []
        self._save_conversations()
        self.logger.info("Cleared all conversations")
    
    def get_stats(self) -> Dict:
        """
        Get memory statistics
        
        Returns:
            Dictionary with statistics
        """
        return {
            "total_conversations": len(self.conversations),
            "memory_categories": len(self.long_term_memory),
            "total_contacts": len(self.contacts),
            "memory_details": {
                category: len(items) if isinstance(items, list) else len(items)
                for category, items in self.long_term_memory.items()
            }
        }