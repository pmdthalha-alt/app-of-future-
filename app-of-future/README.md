# ARIA - Adaptive Remote Intelligence Agent

A personal **AI phone agent** that screens calls, handles texts, logs conversations, and runs from the Flask dashboard in `flask_app/main.py`.

## Current Working Local App

Use the Flask dashboard path, not the old Live Server docs page:

```bash
# from app-of-future/
python flask_app/main.py
```

Then open:

```text
http://127.0.0.1:5000
```

For the iPhone-friendly page, use:

```text
http://127.0.0.1:5000/iphone
```

LM Studio should be running locally on:

```text
http://127.0.0.1:1234
```

## What Can ARIA Do?

- **Answer calls** - AI screens and talks to callers
- **Handle messages** - Auto-reply to SMS with AI
- **Emergency detection** - Alerts you immediately
- **Phone automation** - Control via Tasker (Android) or Shortcuts (iOS)
- **Web dashboard** - Monitor and control everything

## Quick Start

### 1. Get API Keys (Required)

| Service | Cost | Where |
|---------|------|-------|
| OpenAI | ~$0.03/min | platform.openai.com |
| Twilio | ~$1/month | twilio.com |

### 2. Run Locally

```bash
python -m venv venv
venv\Scripts\activate
pip install -r flask_app/requirements.txt
copy .env.example .env
# Edit .env with LM Studio + Twilio values
python flask_app/main.py
```

### 3. Configure Twilio

1. Buy a phone number on Twilio ($1/month)
2. Set webhook URLs:
   - Voice: `https://your-server/incoming-call`
   - SMS: `https://your-server/incoming-sms`

### 4. Open Dashboard

Visit http://127.0.0.1:5000

## Deployment Options

### Option A: Local (for testing)
- Run `python flask_app/main.py`
- Use ngrok to expose to internet
- Configure Twilio webhooks to ngrok URL

### Option B: Cloud (24/7)
Deploy to Railway/Render:
1. Push to GitHub
2. Connect to Railway
3. Add environment variables
4. Deploy

## 📱 Complete System Architecture

### 1. The Frontend (The HUD/Interface)
**Files:** `index.html`, `app.js`, `style.css`, `manifest.json`

This is what you actually see on your screen:
- Beautiful web interface with real-time updates
- Log window for AI conversations
- Input box for commands
- Agent Mode toggle switch
- PWA support for home screen installation

### 2. The Backend (The "Central Nervous System")
**Files:** `server.js`, `package.json`, `.env.example`

This is the actual Bridge that:
- Takes your requests and sends them to the AI
- Decides which phone commands to trigger
- Manages memory and user preferences
- Handles webhook communication

### 3. The Memory & Identity (The "Brain")
**Files:** `config.json`, `memory.json`

These files store your data so ARIA doesn't forget who you are:
- User preferences and settings
- Conversation history
- Contact information
- Learned behaviors

### 4. The Integration (The "Hands")
**Integration Points:** Webhook URLs, Tasker (Android), Shortcuts (iOS)

These connect ARIA to your actual phone:
- Webhooks for receiving phone events
- Tasker profiles for Android automation
- Shortcuts for iOS automation

## 🛠️ Installation & Setup

### Prerequisites
- Node.js (version 16 or higher)
- API key from one of these providers:
  - [Anthropic Claude](https://console.anthropic.com/) (Recommended)
  - [OpenAI](https://platform.openai.com/api-keys)
  - [Google Gemini](https://makersuite.google.com/app/apikey)

### Step-by-Step Setup

1. **Download the Project**
   ```bash
   git clone [repository-url]
   cd app-of-future
   ```

2. **Install Dependencies**
   ```bash
   npm install
   ```

3. **Configure Environment**
   ```bash
   cp .env.example .env
   # Edit .env with your API keys
   ```

4. **Start the Server**
   ```bash
   npm start
   ```

5. **Open the Interface**
   - Navigate to `http://localhost:3000`
   - Install as PWA for best experience

6. **Set Up Phone Integration**
   - Follow platform-specific guides in `docs/`
   - Configure webhooks and automation tools

## 📋 Project Structure

```
app-of-future/
├── index.html              # Main web interface
├── app.js                  # Frontend JavaScript logic
├── style.css               # Complete styling system
├── manifest.json           # PWA configuration
├── server.js               # Backend server (Node.js)
├── package.json            # Dependencies and scripts
├── .env.example            # Environment configuration template
├── config.json             # User preferences and settings
├── memory.json             # Conversation and user memory
├── ARIA_System_Prompt.txt  # AI system prompt
├── README.md               # This file
├── LICENSE                 # MIT License
├── docs/                   # Detailed setup guides
│   ├── ANDROID_SETUP.md    # Android + Tasker setup
│   ├── iOS_SETUP.md        # iOS + Shortcuts setup
│   └── QUICK_START.md      # 5-minute setup guide
└── scripts/                # Setup automation scripts
    ├── setup_android_tasker.bat
    ├── setup_ios_shortcuts.bat
    └── customize_profile.bat
```

## 🎯 Features

### Core AI Integration
- **Multi-Provider Support**: Works with Claude, GPT-4, and Gemini
- **System Prompt Ready**: Complete AI personality and instructions
- **Memory Management**: Remembers conversations and preferences
- **Context Awareness**: Maintains context across interactions

### Phone Management
- **Smart Message Screening**: Classifies messages as urgent/personal/spam/promo
- **Call Handling**: Screens calls, blocks spam, transcribes voicemails
- **App Automation**: Opens apps, runs routines, sets timers
- **Notification Filtering**: Priority-based notification management

### User Experience
- **Two Operation Modes**: PHONE MODE (filtering) and AGENT MODE (full control)
- **Voice Commands**: "Hey ARIA" triggers (requires platform setup)
- **Real-time Interface**: Live updates and conversation history
- **Privacy First**: Never accesses banking or shares location without confirmation

### Advanced Features
- **Ghost Mode**: Makes phone appear inactive while logging everything
- **Contact Tiers**: VIP, known, and unknown contact handling
- **Routines**: Morning, evening, and work automation
- **Session Logging**: Complete audit trail of all actions

## 🔧 Configuration

### AI Provider Setup
Edit `.env` to configure your AI provider:

```bash
# Choose your AI provider
AI_PROVIDER=anthropic  # or openai or gemini

# Add your API key
ANTHROPIC_API_KEY=your_key_here
# or
OPENAI_API_KEY=your_key_here
# or
GEMINI_API_KEY=your_key_here
```

### User Profile Setup
Edit `config.json` to customize your experience:

```json
{
  "userProfile": {
    "name": "Your Name",
    "focusHours": {
      "enabled": true,
      "start": "09:00",
      "end": "17:00"
    },
    "vipContacts": ["Mom", "Dad", "Sarah"],
    "privateContacts": ["Bank", "Doctor"]
  }
}
```

## 📱 Platform Integration

### Android Setup
1. Install Tasker from Google Play Store
2. Install AutoNotification and AutoInput plugins
3. Follow `docs/ANDROID_SETUP.md` for detailed instructions
4. Configure webhooks in Tasker profiles

### iOS Setup
1. Open Shortcuts app
2. Enable "Allow Untrusted Shortcuts" in Settings
3. Follow `docs/iOS_SETUP.md` for detailed instructions
4. Set up Siri shortcuts for voice commands

## 🚀 Usage Examples

### Basic Commands
```
"ARIA, switch to Agent Mode"
"ARIA, check my messages"
"ARIA, reply to John with 'I'll be there in 10 minutes'"
"ARIA, open calendar"
"ARIA, start morning routine"
```

### Advanced Commands
```
"ARIA, enable Ghost Mode until 9 AM"
"ARIA, set focus hours from 9 AM to 5 PM"
"ARIA, add Sarah to VIP contacts"
"ARIA, summarize my notifications from the last hour"
```

## 🔒 Security & Privacy

- **No Banking Access**: Never accesses financial apps without explicit confirmation
- **No Location Sharing**: Never shares location data
- **Private Message Respect**: Never reads private conversations without asking
- **Session Logging**: All actions are logged for review
- **Webhook Security**: Secure authentication for phone integration

## 🤝 Contributing

This is a community-driven project to bridge the gap between AI capabilities and phone automation. Contributions welcome!

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Submit a pull request

## 📄 License

MIT License - see LICENSE file for details.

## 🆘 Support

- Check the troubleshooting sections in platform guides
- Review system requirements
- Ensure all prerequisites are met
- Join community discussions for help

## 🎉 Getting Started

1. **Copy the system prompt** from `ARIA_System_Prompt.txt`
2. **Set up the web interface** using the steps above
3. **Configure your AI provider** with API keys
4. **Customize your profile** in `config.json`
5. **Set up phone integration** following platform guides
6. **Start using ARIA** with voice commands or the web interface

Remember: Start simple and add complexity gradually!

---

**ARIA Project** - Bridging the gap between AI capabilities and phone automation
