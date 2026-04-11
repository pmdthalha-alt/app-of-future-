#!/usr/bin/env python3
"""
ARIA - Autonomous AI Phone Agent
A complete, self-contained AI agent that understands calls/texts and replies automatically.
Uses FREE cloud APIs and can run 24/7.
"""

import os
import sys
import json
import time
import sqlite3
import logging
import threading
from datetime import datetime
from pathlib import Path

# Check for required packages
try:
    from flask import Flask, request, jsonify, render_template, send_from_directory
    from flask_cors import CORS
    import requests
except ImportError as e:
    print(f"ERROR: Missing required package: {e}")
    print("Please install required packages:")
    print("  pip install flask flask-cors requests")
    sys.exit(1)

# ═══════════════════════════════════════════════════════════════
# CONFIGURATION
# ═══════════════════════════════════════════════════════════════

# Free AI APIs (no key required)
FREE_AI_APIS = [
    {
        "name": "Hugging Face Inference API",
        "url": "https://api-inference.huggingface.co/models/microsoft/DialoGPT-medium",
        "headers": {},
        "method": "post_json"
    }
]

# Fallback responses when AI is unavailable
FALLBACK_RESPONSES = {
    "greeting": "Hello! I'm ARIA, your personal AI assistant. How can I help you today?",
    "unknown_caller": "I'm sorry, I can't help you right now. Please leave a message.",
    "emergency": "I understand this is urgent. I'm saving your message and will alert the owner immediately.",
    "goodbye": "Thank you for calling. Have a great day!",
    "take_message": "Please leave your message after the tone and I'll make sure the owner gets it.",
    "default": "I understand. Let me save that for you. Is there anything else you need?"
}

# Database setup
DB_PATH = Path("data/aria_agent.db")
DB_PATH.parent.mkdir(exist_ok=True)

# Flask app
app = Flask(__name__, 
            static_folder='static',
            template_folder='templates')
CORS(app)

# Global state
agent_state = {
    "enabled": False,
    "running": False,
    "start_time": None,
