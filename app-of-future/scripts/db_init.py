#!/usr/bin/env python3
"""
Database Initialization Script for ARIA Flask Application
This script creates the necessary database tables for the ARIA project.
"""

import sqlite3
import os
from datetime import datetime

def create_database():
    """Create the SQLite database and tables"""
    
    # Database configuration
    db_path = "app.db"
    
    print("🗄️  Initializing ARIA Database...")
    print("================================")
    
    try:
        # Connect to database (creates file if it doesn't exist)
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        print(f"✅ Connected to database: {db_path}")
        
        # Create users table
        print("📝 Creating users table...")
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                email TEXT UNIQUE NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                last_login TIMESTAMP,
                preferences TEXT DEFAULT '{}'
            )
        ''')
        print("✅ Users table created")
        
        # Create conversations table
        print("💬 Creating conversations table...")
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS conversations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                message TEXT NOT NULL,
                response TEXT NOT NULL,
                action TEXT,
                mode TEXT DEFAULT 'PHONE_MODE',
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (id)
            )
        ''')
        print("✅ Conversations table created")
        
        # Create actions table
        print("⚙️  Creating actions table...")
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS actions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                action_type TEXT NOT NULL,
                action_data TEXT,
                status TEXT DEFAULT 'pending',
                executed_at TIMESTAMP,
                error_message TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        print("✅ Actions table created")
        
        # Create system logs table
        print("📋 Creating system logs table...")
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS system_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                level TEXT NOT NULL,
                message TEXT NOT NULL,
                source TEXT,
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        print("✅ System logs table created")
        
        # Create settings table
        print("⚙️  Creating settings table...")
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS settings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                key TEXT UNIQUE NOT NULL,
                value TEXT NOT NULL,
                description TEXT,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        print("✅ Settings table created")
        
        # Insert default settings
        print("🔧 Inserting default settings...")
        default_settings = [
            ('app_name', 'ARIA', 'Application name'),
            ('version', '1.0.0', 'Application version'),
            ('debug_mode', 'true', 'Enable debug mode'),
            ('max_conversations', '1000', 'Maximum number of conversations to keep'),
            ('log_level', 'INFO', 'Logging level (DEBUG, INFO, WARNING, ERROR)'),
            ('ai_model', 'gpt-4o', 'Default AI model to use'),
            ('response_timeout', '30', 'AI response timeout in seconds'),
        ]
        
        cursor.executemany('''
            INSERT OR IGNORE INTO settings (key, value, description) VALUES (?, ?, ?)
        ''', default_settings)
        print("✅ Default settings inserted")
        
        # Commit changes
        conn.commit()
        print("💾 Changes committed to database")
        
        # Display database info
        print("\n📊 Database Information:")
        print("========================")
        
        # Count records in each table
        tables = ['users', 'conversations', 'actions', 'system_logs', 'settings']
        for table in tables:
            cursor.execute(f"SELECT COUNT(*) FROM {table}")
            count = cursor.fetchone()[0]
            print(f"  {table}: {count} records")
        
        # Database file size
        if os.path.exists(db_path):
            size = os.path.getsize(db_path)
            print(f"\n📁 Database file size: {size:,} bytes")
        
        print(f"\n🎉 Database initialization complete!")
        print(f"📍 Database location: {os.path.abspath(db_path)}")
        
    except sqlite3.Error as e:
        print(f"❌ Database error: {e}")
        return False
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        return False
    finally:
        if conn:
            conn.close()
            print("🔌 Database connection closed")
    
    return True

def backup_database():
    """Create a backup of the current database"""
    import shutil
    
    db_path = "app.db"
    backup_path = f"app_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.db"
    
    if os.path.exists(db_path):
        try:
            shutil.copy2(db_path, backup_path)
            print(f"📦 Database backup created: {backup_path}")
            return True
        except Exception as e:
            print(f"❌ Backup failed: {e}")
            return False
    else:
        print("⚠️  No database found to backup")
        return False

def main():
    """Main function to run database initialization"""
    import sys
    
    print("🚀 ARIA Database Initialization Script")
    print("=====================================")
    print()
    
    # Check command line arguments
    if len(sys.argv) > 1:
        if sys.argv[1] == 'backup':
            backup_database()
            return
        elif sys.argv[1] == 'init':
            create_database()
            return
        else:
            print("Usage: python db_init.py [init|backup]")
            print("  init   - Initialize/create database tables")
            print("  backup - Create a backup of current database")
            return
    
    # Default action: initialize database
    create_database()

if __name__ == "__main__":
    main()