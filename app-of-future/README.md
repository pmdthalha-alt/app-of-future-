# 🤖 ARIA - Mohammed's Personal AI Agent

> **100% FREE • 24/7 Operation • No Monthly Fees • Complete Privacy**

ARIA is a professional AI phone agent that answers your calls, manages messages, and controls your communications - completely free!

![ARIA Dashboard](https://via.placeholder.com/800x400/6366f1/ffffff?text=ARIA+AI+Agent+Dashboard)

## ✨ Features

- 🎯 **AI-Powered Call Answering** - Understands and responds to callers
- 📱 **Multi-Platform Support** - Phone, SMS, Gmail, WhatsApp, Telegram
- 🆓 **100% Free** - No subscriptions, no Twilio costs
- 🔒 **Complete Privacy** - Everything runs on your hardware
- 🎨 **Professional Interface** - Beautiful, modern dashboard
- 🔄 **Auto-Fallback AI** - Multiple free AI providers
- 📊 **Real-Time Analytics** - Track all interactions
- 🚀 **24/7 Operation** - Runs continuously with auto-recovery

## 🚀 Quick Start

### 1. Install (One-Time)

Double-click `ARIA_SETUP.exe.bat` and follow the prompts.

### 2. Start the Server

Double-click `start_aria.bat`

### 3. Open Dashboard

Go to **http://localhost:5000**

### 4. Set Up Free Phone Integration

Follow the guide in **FREE_SOLUTION.md** to connect your Android phone.

## 📋 What's Included

```
ARIA/
├── 📱 Dashboard (Web Interface)
│   ├── Main Dashboard - Control center
│   ├── iPhone View - Mobile interface
│   ├── Contacts - Manage contacts
│   ├── Activity Log - View all interactions
│   └── Settings - Configure everything
│
├── 🧠 AI Engine
│   ├── Hugging Face (FREE) - Primary AI
│   ├── Google Gemini (Optional) - Better quality
│   ├── Ollama (Optional) - Local AI
│   └── Auto-Fallback - Switches when one fails
│
├── 📞 Phone Integration
│   ├── Android + Macrodroid (FREE)
│   ├── Google Voice (FREE)
│   ├── TextNow (FREE)
│   └── Twilio (PAID - Optional)
│
├── 💬 Message Platforms
│   ├── SMS (via Android)
│   ├── Gmail (FREE API)
│   ├── WhatsApp (via Twilio)
│   └── Telegram (FREE Bot)
│
└── 🗄️ Database
    ├── SQLite (Built-in)
    ├── Contacts
    ├── Call Logs
    ├── Messages
    └── Activity History
```

## 🆓 100% Free Stack

| Component | Service | Cost |
|-----------|---------|------|
| **AI Brain** | Hugging Face | FREE |
| **Phone Number** | Google Voice / TextNow | FREE |
| **Automation** | Macrodroid | FREE |
| **Server** | Your Computer | FREE |
| **Database** | SQLite | FREE |
| **Total** | | **$0.00/month** |

## 🎯 How It Works

### Phone Call Flow

```
1. Call comes to your Android phone
2. Macrodroid detects the call
3. Sends call data to ARIA server
4. AI answers with professional greeting
5. Caller speaks → AI transcribes
6. AI understands and generates response
7. Response sent back to phone
8. Phone speaks response to caller
9. Everything saved to database
```

### Message Flow

```
1. Message received (SMS/Gmail/Telegram)
2. Webhook sends to ARIA
3. AI analyzes message
4. Generates intelligent response
5. Sends reply automatically
6. Logs interaction
```

## 🛠️ Installation

### Automatic Setup

1. Download the project
2. Double-click `ARIA_SETUP.exe.bat`
3. Wait for installation to complete
4. Follow the setup prompts

### Manual Setup

```bash
# Clone or download the project
cd app-of-future

# Create virtual environment
python -m venv venv

# Activate virtual environment
venv\Scripts\activate  # Windows
source venv/bin/activate  # Mac/Linux

# Install dependencies
pip install flask flask-cors flask-sqlalchemy python-dotenv requests

# Configure environment
cp flask_app/.env.example flask_app/.env
# Edit .env with your settings

# Create data directories
mkdir data data/recordings data/logs

# Start the server
python flask_app/main.py
```

## 📱 Android Setup (For Real Calls)

### Step 1: Install Macrodroid

1. Download from [Google Play Store](https://play.google.com/store/apps/details?id=com.arlosoft.macrodroid)
2. Grant all permissions
3. Enable accessibility features

### Step 2: Create Call Macro

```
Trigger: Call Incoming → Any Number
Action: HTTP POST
URL: http://YOUR_COMPUTER_IP:5000/incoming-call
Content Type: application/json
Data: {"from": "{call_number}", "to": "{call_destination}"}
```

### Step 3: Create SMS Macro

```
Trigger: SMS Received → Any Number
Action: HTTP POST
URL: http://YOUR_COMPUTER_IP:5000/incoming-sms
Content Type: application/json
Data: {"from": "{sms_number}", "message": "{sms_message}"}
```

### Step 4: Configure Response Handling

```
Trigger: HTTP Response from ARIA
Action: Text-to-Speech → Speak response
Action: Answer Call (if needed)
```

**Detailed guide:** See `FREE_SOLUTION.md`

## 🎮 Using the Dashboard

### Main Dashboard

- **Agent Status** - Toggle AI on/off
- **Quick Stats** - Calls, messages, contacts
- **Recent Activity** - Latest interactions
- **System Health** - AI status, database size

### Try ARIA (Test AI)

1. Go to "Try ARIA" section
2. Type a message or question
3. Click "Run"
4. Watch AI generate intelligent response
5. See which AI provider was used

### Contacts

- Add contacts your AI should recognize
- Set special handling for VIP contacts
- Import/export contact lists

### Activity Log

- View all calls and messages
- Filter by date, type, priority
- Export logs as CSV
- Search through history

### Settings

- AI Provider settings
- Phone integration settings
- Notification preferences
- Database management

## 🔧 Configuration

### Environment Variables (.env)

```ini
# AI Settings
USE_HUGGINGFACE=true          # FREE AI
USE_GOOGLE_GEMINI=false       # Optional
USE_OLLAMA=false              # Optional (local)
USE_OPENAI=false              # Optional (paid)

# Android Integration
LOCAL_IP=192.168.1.100        # Your computer IP
PORT=5000                     # Server port
ANDROID_WEBHOOK_SECRET=secret # Security key

# Gmail (Optional)
USE_GMAIL=false
GMAIL_CREDENTIALS_FILE=credentials.json

# Telegram (Optional)
USE_TELEGRAM=false
TELEGRAM_BOT_TOKEN=
TELEGRAM_CHAT_ID=

# Agent Settings
AGENT_NAME=ARIA
USER_NAME=Mohammed
LANGUAGE=en-US
```

## 📊 API Endpoints

### Test AI
```
POST /api/ask
{
  "message": "Hello, is Mohammed available?",
  "context": "phone_call"
}
```

### Incoming Call
```
POST /incoming-call
{
  "from": "+1234567890",
  "to": "+0987654321"
}
```

### Incoming SMS
```
POST /incoming-sms
{
  "from": "+1234567890",
  "message": "Hey, are you free?"
}
```

### Get Status
```
GET /api/status
```

## 🐛 Troubleshooting

### Server Won't Start

```bash
# Check Python version
python --version  # Should be 3.8+

# Reinstall dependencies
pip install -r requirements.txt

# Check port is free
netstat -ano | findstr :5000
```

### AI Not Responding

1. Check Hugging Face status
2. Verify internet connection
3. Check .env settings
4. Look at logs in data/logs/

### Android Not Connecting

1. Ensure same WiFi network
2. Check firewall settings
3. Verify computer IP address
4. Test with: `ping YOUR_COMPUTER_IP`

### Database Errors

```bash
# Reset database
rm data/aria.db
# Restart server - will create new database
```

## 📚 Documentation

- **FREE_SOLUTION.md** - Complete free phone setup guide
- **INTEGRATIONS_GUIDE.md** - Multi-platform integration
- **HOW_TO_RUN.txt** - Quick start guide
- **API_DOCS.md** - Full API documentation

## 🤝 Contributing

This is a personal project, but feel free to:
- Report bugs
- Suggest features
- Submit improvements

## 📄 License

MIT License - Feel free to use and modify

## 🙏 Credits

- **Hugging Face** - FREE AI inference
- **Flask** - Web framework
- **Macrodroid** - Android automation
- **Google Voice** - FREE phone number

---

**Built with ❤️ by Mohammed**

*Your personal AI agent that works 24/7, completely free!*