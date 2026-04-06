# ARIA - AI Phone Agent Setup Guide

## Overview

ARIA is an AI-powered phone agent that:
- Answers your calls automatically
- Talks to callers using AI
- Detects emergencies and alerts you
- Sends you transcripts and recordings

## Prerequisites

1. **Python 3.8+** installed
2. **Twilio account** for phone calls
3. **OpenAI account** for AI responses
4. **ElevenLabs account** for voice output

## Step 1: Get API Keys

### OpenAI (AI Brain)
1. Go to https://platform.openai.com/
2. Sign up/Login
3. Go to API Keys
4. Create new key (save it!)

### ElevenLabs (AI Voice)
1. Go to https://elevenlabs.io/
2. Sign up/Login
3. Go to Profile > API Key
4. Copy your API key

### Twilio (Phone Calls)
1. Go to https://www.twilio.com/
2. Sign up/Login
3. Create a project (Phone Numbers)
4. Get your Account SID, Auth Token
5. Buy a phone number ($1/month)

## Step 2: Configure

Copy `.env.example` to `.env` and fill in:
```
OPENAI_API_KEY=sk-xxx...
ELEVENLABS_API_KEY=xxx...
TWILIO_ACCOUNT_SID=ACxxx...
TWILIO_AUTH_TOKEN=xxx...
TWILIO_PHONE_NUMBER=+1234567890
USER_PHONE=+1234567890
```

## Step 3: Run the Server

```bash
# Windows
setup.bat

# Or manually
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python aria_server.py
```

## Step 4: Connect Twilio

1. Go to Twilio Console > Phone Numbers
2. Click your number
3. Under "Voice & Fax" > "A Call Comes In":
   ```
   https://your-server.com/incoming-call
   ```
4. Save

### For testing locally (need tunneling):
```bash
# Install ngrok
pip install pyngrok

# Run tunneling
ngrok http 5000
```

Use the ngrok URL in Twilio webhook configuration.

## Step 5: Test

1. Call your Twilio number
2. ARIA should answer and greet you
3. Speak and see the AI respond
4. Check dashboard at http://localhost:5000

## Emergency Testing

Say any of these words to test emergency detection:
- "emergency", "help", "urgent", "911"
- "hospital", "police", "accident"
- "dying", "critical", "not breathing"

You should receive an SMS alert.

## Troubleshooting

### "Module not found" error
- Run: `pip install -r requirements.txt`

### Twilio webhook not working
- Use ngrok to expose local server
- Check webhook URL in Twilio console

### AI not responding
- Check OpenAI API key in .env
- Check API key has credits

### No voice output
- Check ElevenLabs API key
- Try different voice ID

## Cost Estimate

- Twilio: ~$1/month phone number + $0.01/min calls
- OpenAI: ~$0.03/min of AI processing
- ElevenLabs: ~$0.30/min of voice output

Average call (2 min): ~$0.80

## Files Created

```
app-of-future/
├── aria_server.py      # Main server (Flask + Twilio)
├── requirements.txt    # Python dependencies
├── templates/index.html # Web dashboard
├── .env.example       # Configuration template
├── setup.bat          # Windows setup script
└── docs/
    └── SETUP.md       # This file
```

## Next Steps

1. Deploy to cloud (Render/Railway) for 24/7 availability
2. Add more AI personalities
3. Add call recording storage
4. Add calendar integration