#!/usr/bin/env python3
"""
Database Manager - Data persistence layer
Supports SQLite, PostgreSQL, MongoDB, and Redis
"""

from typing import Dict, Any, Optional, List, Union
import json
import sqlite3
import threading
from datetime import datetime
from pathlib import Path
from contextlib import contextmanager
from utils.logger import get_logger


class DatabaseManager:
    """
    Professional database management with multiple backend support
    """
    
    def __init__(self, config: Dict[str, Any]):
        """
        Initialize Database Manager
        
        Args:
            config: Database configuration
        """
        self.config = config
        self.logger = get_logger()
        
        # Database type
        self.db_type = config.get("type", "sqlite")
        self.db_path = config.get("path", "./data/ai_system.db")
        
        # Connection settings
        self.connection_string = config.get("connection_string", "")
        self.pool_size = config.get("pool_size", 10)
        
        # Connection pool
        self._local = threading.local()
        
        # Initialize database
        self._initialize()
    
    def _initialize(self):
        """Initialize database connection"""
        try:
            if self.db_type == "sqlite":
                self._init_sqlite()
            elif self.db_type == "postgresql":
                self._init_postgresql()
            elif self.db_type == "mongodb":
                self._init_mongodb()
            elif self.db_type == "redis":
                self._init_redis()
            
            self.logger.info(f"Database initialized: {self.db_type}")
            
        except Exception as e:
            self.logger.error(f"Database initialization failed: {e}")
            raise
    
    def _init_sqlite(self):
        """Initialize SQLite database"""
        # Ensure data directory exists
        db_path = Path(self.db_path)
        db_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Create tables
        conn = self.get_connection()
        cursor = conn.cursor()
        
        # Users table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id TEXT PRIMARY KEY,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                email TEXT,
                role TEXT DEFAULT 'user',
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
                last_login TEXT,
                is_active INTEGER DEFAULT 1
            )
        ''')
        
        # Conversations table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS conversations (
                id TEXT PRIMARY KEY,
                user_id TEXT,
                title TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
                metadata TEXT,
                FOREIGN KEY (user_id) REFERENCES users(id)
            )
        ''')
        
        # Messages table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS messages (
                id TEXT PRIMARY KEY,
                conversation_id TEXT NOT NULL,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                timestamp TEXT DEFAULT CURRENT_TIMESTAMP,
                metadata TEXT,
                FOREIGN KEY (conversation_id) REFERENCES conversations(id)
            )
        ''')
        
        # Memory table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS memory (
                id TEXT PRIMARY KEY,
                category TEXT NOT NULL,
                key TEXT NOT NULL,
                value TEXT NOT NULL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(category, key)
            )
        ''')
        
        # Contacts table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS contacts (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                info TEXT NOT NULL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Sessions table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS sessions (
                id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                token TEXT NOT NULL,
                expires_at TEXT NOT NULL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id)
            )
        ''')
        
        # API logs table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS api_logs (
                id TEXT PRIMARY KEY,
                endpoint TEXT NOT NULL,
                method TEXT NOT NULL,
                status_code INTEGER,
                response_time REAL,
                ip_address TEXT,
                user_agent TEXT,
                timestamp TEXT DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Create indexes
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_conversations_user_id ON conversations(user_id)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_messages_conversation_id ON messages(conversation_id)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_memory_category ON memory(category)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_memory_key ON memory(key)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_api_logs_timestamp ON api_logs(timestamp)')
        
        conn.commit()
        conn.close()
    
    def _init_postgresql(self):
        """Initialize PostgreSQL database"""
        try:
            import psycopg2  # type: ignore[import-not-found]
            from psycopg2 import pool  # type: ignore[import-not-found]
            
            self.connection_pool = pool.SimpleConnectionPool(
                1, self.pool_size,
                dsn=self.connection_string
            )
            
            self.logger.info("PostgreSQL connection pool created")
            
        except ImportError:
            self.logger.warning("psycopg2 not installed, falling back to SQLite")
            self.db_type = "sqlite"
            self._init_sqlite()
    
    def _init_mongodb(self):
        """Initialize MongoDB database"""
        try:
            from pymongo import MongoClient  # type: ignore[import-not-found]
            
            self.client = MongoClient(self.connection_string)
            self.db = self.client.get_database()
            
            # Create collections
            self.collections = {
                "users": self.db["users"],
                "conversations": self.db["conversations"],
                "messages": self.db["messages"],
                "memory": self.db["memory"],
                "contacts": self.db["contacts"],
                "sessions": self.db["sessions"],
                "api_logs": self.db["api_logs"]
            }
            
            # Create indexes
            self.collections["conversations"].create_index("user_id")
            self.collections["messages"].create_index("conversation_id")
            self.collections["memory"].create_index([("category", 1), ("key", 1)])
            
            self.logger.info("MongoDB initialized")
            
        except ImportError:
            self.logger.warning("pymongo not installed, falling back to SQLite")
            self.db_type = "sqlite"
            self._init_sqlite()
    
    def _init_redis(self):
        """Initialize Redis database"""
        try:
            import redis  # type: ignore[import-not-found]
            
            self.redis = redis.from_url(self.connection_string)
            self.logger.info("Redis initialized")
            
        except ImportError:
            self.logger.warning("redis not installed, falling back to SQLite")
            self.db_type = "sqlite"
            self._init_sqlite()
    
    @contextmanager
    def get_connection(self):
        """Get database connection (context manager)"""
        conn = None
        try:
            if self.db_type == "sqlite":
                conn = sqlite3.connect(self.db_path)
                conn.row_factory = sqlite3.Row
            elif self.db_type == "postgresql":
                conn = self.connection_pool.getconn()
            
            yield conn
            
        finally:
            if conn and self.db_type == "postgresql":
                self.connection_pool.putconn(conn)
            elif conn:
                conn.close()
    
    def execute(self, query: str, params: tuple = ()) -> List[Dict]:
        """
        Execute SQL query
        
        Args:
            query: SQL query
            params: Query parameters
            
        Returns:
            List of result rows
        """
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(query, params)
            
            if query.strip().upper().startswith('SELECT'):
                results = [dict(row) for row in cursor.fetchall()]
            else:
                conn.commit()
                results = []
            
            return results
    
    # User operations
    def create_user(self, user_id: str, username: str, password_hash: str, email: str = None, role: str = "user") -> bool:
        """Create new user"""
        try:
            self.execute(
                "INSERT INTO users (id, username, password_hash, email, role) VALUES (?, ?, ?, ?, ?)",
                (user_id, username, password_hash, email, role)
            )
            return True
        except Exception as e:
            self.logger.error(f"Failed to create user: {e}")
            return False
    
    def get_user(self, user_id: str = None, username: str = None) -> Optional[Dict]:
        """Get user by ID or username"""
        if user_id:
            results = self.execute("SELECT * FROM users WHERE id = ?", (user_id,))
        elif username:
            results = self.execute("SELECT * FROM users WHERE username = ?", (username,))
        else:
            return None
        
        return results[0] if results else None
    
    def update_user(self, user_id: str, **kwargs) -> bool:
        """Update user fields"""
        set_clause = ", ".join([f"{k} = ?" for k in kwargs.keys()])
        values = list(kwargs.values()) + [user_id]
        
        self.execute(
            f"UPDATE users SET {set_clause}, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
            tuple(values)
        )
        return True
    
    def delete_user(self, user_id: str) -> bool:
        """Delete user"""
        self.execute("DELETE FROM users WHERE id = ?", (user_id,))
        return True
    
    # Conversation operations
    def create_conversation(self, conv_id: str, user_id: str = None, title: str = None, metadata: Dict = None) -> bool:
        """Create new conversation"""
        self.execute(
            "INSERT INTO conversations (id, user_id, title, metadata) VALUES (?, ?, ?, ?)",
            (conv_id, user_id, title, json.dumps(metadata) if metadata else None)
        )
        return True
    
    def get_conversation(self, conv_id: str) -> Optional[Dict]:
        """Get conversation by ID"""
        results = self.execute("SELECT * FROM conversations WHERE id = ?", (conv_id,))
        return results[0] if results else None
    
    def get_user_conversations(self, user_id: str, limit: int = 10, offset: int = 0) -> List[Dict]:
        """Get conversations for a user"""
        return self.execute(
            "SELECT * FROM conversations WHERE user_id = ? ORDER BY created_at DESC LIMIT ? OFFSET ?",
            (user_id, limit, offset)
        )
    
    def update_conversation(self, conv_id: str, **kwargs) -> bool:
        """Update conversation"""
        set_clause = ", ".join([f"{k} = ?" for k in kwargs.keys()])
        values = list(kwargs.values()) + [conv_id]
        
        self.execute(
            f"UPDATE conversations SET {set_clause}, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
            tuple(values)
        )
        return True
    
    def delete_conversation(self, conv_id: str) -> bool:
        """Delete conversation and its messages"""
        self.execute("DELETE FROM messages WHERE conversation_id = ?", (conv_id,))
        self.execute("DELETE FROM conversations WHERE id = ?", (conv_id,))
        return True
    
    # Message operations
    def create_message(self, msg_id: str, conv_id: str, role: str, content: str, metadata: Dict = None) -> bool:
        """Create new message"""
        self.execute(
            "INSERT INTO messages (id, conversation_id, role, content, metadata) VALUES (?, ?, ?, ?, ?)",
            (msg_id, conv_id, role, content, json.dumps(metadata) if metadata else None)
        )
        return True
    
    def get_messages(self, conv_id: str, limit: int = 50, offset: int = 0) -> List[Dict]:
        """Get messages for a conversation"""
        return self.execute(
            "SELECT * FROM messages WHERE conversation_id = ? ORDER BY timestamp ASC LIMIT ? OFFSET ?",
            (conv_id, limit, offset)
        )
    
    def delete_message(self, msg_id: str) -> bool:
        """Delete message"""
        self.execute("DELETE FROM messages WHERE id = ?", (msg_id,))
        return True
    
    # Memory operations
    def save_memory(self, category: str, key: str, value: Any) -> bool:
        """Save memory entry"""
        self.execute(
            "INSERT OR REPLACE INTO memory (id, category, key, value, updated_at) VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP)",
            (f"{category}:{key}", category, key, json.dumps(value) if not isinstance(value, str) else value)
        )
        return True
    
    def get_memory(self, category: str, key: str = None) -> Optional[Any]:
        """Get memory entry"""
        if key:
            results = self.execute(
                "SELECT value FROM memory WHERE category = ? AND key = ?",
                (category, key)
            )
        else:
            results = self.execute(
                "SELECT key, value FROM memory WHERE category = ?",
                (category,)
            )
        
        if not results:
            return None
        
        if key:
            value = results[0]["value"]
            try:
                return json.loads(value)
            except:
                return value
        else:
            return {r["key"]: json.loads(r["value"]) for r in results}
    
    def delete_memory(self, category: str, key: str = None) -> bool:
        """Delete memory entry"""
        if key:
            self.execute("DELETE FROM memory WHERE category = ? AND key = ?", (category, key))
        else:
            self.execute("DELETE FROM memory WHERE category = ?", (category,))
        return True
    
    def search_memory(self, query: str, limit: int = 10) -> List[Dict]:
        """Search memory entries"""
        return self.execute(
            "SELECT * FROM memory WHERE value LIKE ? LIMIT ?",
            (f"%{query}%", limit)
        )
    
    # Contact operations
    def create_contact(self, contact_id: str, name: str, info: Dict) -> bool:
        """Create new contact"""
        self.execute(
            "INSERT INTO contacts (id, name, info) VALUES (?, ?, ?)",
            (contact_id, name, json.dumps(info))
        )
        return True
    
    def get_contact(self, contact_id: str) -> Optional[Dict]:
        """Get contact by ID"""
        results = self.execute("SELECT * FROM contacts WHERE id = ?", (contact_id,))
        
        if results:
            contact = dict(results[0])
            contact["info"] = json.loads(contact["info"])
            return contact
        
        return None
    
    def update_contact(self, contact_id: str, **kwargs) -> bool:
        """Update contact"""
        if "info" in kwargs:
            kwargs["info"] = json.dumps(kwargs["info"])
        
        set_clause = ", ".join([f"{k} = ?" for k in kwargs.keys()])
        values = list(kwargs.values()) + [contact_id]
        
        self.execute(
            f"UPDATE contacts SET {set_clause}, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
            tuple(values)
        )
        return True
    
    def delete_contact(self, contact_id: str) -> bool:
        """Delete contact"""
        self.execute("DELETE FROM contacts WHERE id = ?", (contact_id,))
        return True
    
    def get_all_contacts(self) -> List[Dict]:
        """Get all contacts"""
        results = self.execute("SELECT * FROM contacts")
        
        contacts = []
        for row in results:
            contact = dict(row)
            contact["info"] = json.loads(contact["info"])
            contacts.append(contact)
        
        return contacts
    
    # Session operations
    def create_session(self, session_id: str, user_id: str, token: str, expires_at: str) -> bool:
        """Create new session"""
        self.execute(
            "INSERT INTO sessions (id, user_id, token, expires_at) VALUES (?, ?, ?, ?)",
            (session_id, user_id, token, expires_at)
        )
        return True
    
    def get_session(self, session_id: str = None, token: str = None) -> Optional[Dict]:
        """Get session by ID or token"""
        if session_id:
            results = self.execute("SELECT * FROM sessions WHERE id = ? AND expires_at > CURRENT_TIMESTAMP", (session_id,))
        elif token:
            results = self.execute("SELECT * FROM sessions WHERE token = ? AND expires_at > CURRENT_TIMESTAMP", (token,))
        else:
            return None
        
        return results[0] if results else None
    
    def delete_session(self, session_id: str) -> bool:
        """Delete session"""
        self.execute("DELETE FROM sessions WHERE id = ?", (session_id,))
        return True
    
    def cleanup_expired_sessions(self) -> int:
        """Remove expired sessions"""
        self.execute("DELETE FROM sessions WHERE expires_at <= CURRENT_TIMESTAMP")
        return True
    
    # API logging
    def log_api_request(self, endpoint: str, method: str, status_code: int, response_time: float, ip_address: str = None, user_agent: str = None) -> bool:
        """Log API request"""
        import uuid
        self.execute(
            "INSERT INTO api_logs (id, endpoint, method, status_code, response_time, ip_address, user_agent) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (str(uuid.uuid4()), endpoint, method, status_code, response_time, ip_address, user_agent)
        )
        return True
    
    def get_api_stats(self, hours: int = 24) -> Dict:
        """Get API statistics"""
        stats = {}
        
        # Total requests
        results = self.execute(
            "SELECT COUNT(*) as total FROM api_logs WHERE timestamp >= datetime('now', ?)",
            (f'-{hours} hours',)
        )
        stats["total_requests"] = results[0]["total"] if results else 0
        
        # Requests by endpoint
        results = self.execute(
            "SELECT endpoint, COUNT(*) as count FROM api_logs WHERE timestamp >= datetime('now', ?) GROUP BY endpoint ORDER BY count DESC",
            (f'-{hours} hours',)
        )
        stats["by_endpoint"] = {r["endpoint"]: r["count"] for r in results}
        
        # Average response time
        results = self.execute(
            "SELECT AVG(response_time) as avg_time FROM api_logs WHERE timestamp >= datetime('now', ?)",
            (f'-{hours} hours',)
        )
        stats["avg_response_time"] = results[0]["avg_time"] if results and results[0]["avg_time"] else 0
        
        return stats
    
    # Statistics
    def get_stats(self) -> Dict:
        """Get database statistics"""
        stats = {}
        
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            for table in ["users", "conversations", "messages", "memory", "contacts", "sessions"]:
                try:
                    cursor.execute(f"SELECT COUNT(*) as count FROM {table}")
                    result = cursor.fetchone()
                    stats[table] = result["count"] if result else 0
                except:
                    stats[table] = 0
        
        return stats
    
    def backup(self, backup_path: str) -> bool:
        """Backup database"""
        import shutil
        
        try:
            if self.db_type == "sqlite":
                shutil.copy2(self.db_path, backup_path)
                return True
            else:
                self.logger.warning("Backup not implemented for this database type")
                return False
        except Exception as e:
            self.logger.error(f"Backup failed: {e}")
            return False
    
    def close(self):
        """Close database connections"""
        if self.db_type == "postgresql" and hasattr(self, 'connection_pool'):
            self.connection_pool.closeall()
        elif self.db_type == "mongodb" and hasattr(self, 'client'):
            self.client.close()
        elif self.db_type == "redis" and hasattr(self, 'redis'):
            self.redis.close()
        
        self.logger.info("Database connections closed")