#!/bin/bash
# ARIA - Startup script for always-on service
# Run this to start the AI agent - it will keep running 24/7

echo "========================================"
echo "  ARIA - AI Phone Agent"
echo "========================================"
echo ""

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python -m venv venv
fi

# Activate virtual environment
source venv/bin/activate

# Install dependencies if needed
if [ ! -f "venv/.deps_installed" ]; then
    echo "Installing dependencies..."
    pip install -r requirements.txt
    touch venv/.deps_installed
fi

# Check for .env file
if [ ! -f ".env" ]; then
    if [ -f ".env.example" ]; then
        cp .env.example .env
        echo "Created .env from template - EDIT IT WITH YOUR API KEYS!"
    fi
fi

# Check API keys
python -c "
import os
from dotenv import load_dotenv
load_dotenv()

keys = {
    'OPENAI_API_KEY': 'OpenAI',
    'TWILIO_ACCOUNT_SID': 'Twilio SID',
    'TWILIO_AUTH_TOKEN': 'Twilio Token',
    'TWILIO_PHONE_NUMBER': 'Twilio Phone',
    'USER_PHONE': 'Your Phone'
}

missing = []
for key, name in keys.items():
    if not os.getenv(key):
        missing.append(name)

if missing:
    print('WARNING: Missing API keys: ' + ', '.join(missing))
    print('Edit .env file and add your keys!')
else:
    print('All API keys configured!')
"

echo ""
echo "Starting ARIA..."
echo "Web dashboard: http://localhost:5000"
echo "Twilio webhooks: /incoming-call, /incoming-sms"
echo ""

# Run the Flask dashboard from flask_app/main.py
export FLASK_ENV=production
python flask_app/main.py
