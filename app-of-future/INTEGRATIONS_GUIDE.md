# ARIA Multi-Platform Integration Guide

## 🎯 Supported Platforms

| Platform | Method | Cost | Difficulty |
|----------|--------|------|------------|
| **Phone Calls/SMS** | Twilio API | $0.007/min | Easy |
| **Gmail** | Gmail API | Free | Medium |
| **WhatsApp** | Twilio WhatsApp API | $0.005/msg | Easy |
| **Snapchat** | Not officially supported | - | Hard |
| **Telegram** | Telegram Bot API | Free | Easy |
| **Discord** | Discord Bot API | Free | Easy |
| **Slack** | Slack Bot API | Free | Easy |

---

## 📧 Gmail Integration

### Step 1: Enable Gmail API
1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create new project
3. Enable Gmail API
4. Create OAuth 2.0 credentials
5. Download credentials.json

### Step 2: Install Gmail Library
```bash
pip install google-auth google-auth-oauthlib google-auth-httplib2 google-api-python-client
```

### Step 3: Configure `.env`
```
# Gmail
GMAIL_CREDENTIALS_FILE=credentials.json
GMAIL_TOKEN_FILE=token.json
GMAIL_WATCH_LABEL=INBOX
USE_GMAIL=true
```

### Step 4: How It Works
- ARIA monitors your Gmail inbox
- When new email arrives, AI analyzes it
- Can auto-reply based on your settings
- Urgent emails trigger notifications

---

## 💬 WhatsApp Integration

### Step 1: Twilio WhatsApp API
1. Go to [Twilio WhatsApp](https://www.twilio.com/whatsapp)
2. Enable WhatsApp sandbox (free testing)
3. Get your WhatsApp-enabled Twilio number

### Step 2: Configure `.env`
```
# WhatsApp via Twilio
TWILIO_ACCOUNT_SID=ACxxxxx
TWILIO_AUTH_TOKEN=your_token
TWILIO_WHATSAPP_NUMBER=whatsapp:+1234567890
USE_WHATSAPP=true
```

### Step 3: How It Works
- Messages sent to your WhatsApp number
- ARIA receives and processes them
- AI generates and sends replies
- All conversations saved

---

## 📱 Snapchat Integration

⚠️ **Note:** Snapchat does NOT have an official API for personal accounts.

### Options:
1. **Snap Kit** (for businesses) - Limited functionality
2. **Third-party tools** - Not recommended (security risk)
3. **Forwarding approach** - Forward important snaps to email/Twilio

### Recommended Workaround:
Use email forwarding or connect through Twilio if you have a business account.

---

## ✈️ Telegram Integration (FREE & Easy!)

### Step 1: Create Telegram Bot
1. Message [@BotFather](https://t.me/botfather) on Telegram
2. Send `/newbot`
3. Follow prompts to create bot
4. Get your bot token

### Step 2: Configure `.env`
```
# Telegram
TELEGRAM_BOT_TOKEN=your_bot_token
TELEGRAM_CHAT_ID=your_chat_id
USE_TELEGRAM=true
```

### Step 3: How It Works
- Forward messages to your Telegram bot
- ARIA processes and replies
- Free and unlimited!

---

## 🔧 Universal Message Handler

The system uses a unified message format:

```python
{
    "platform": "gmail|whatsapp|telegram|sms",
    "sender": "email/phone/username",
    "message": "the actual message",
    "timestamp": "2024-01-01T12:00:00Z",
    "thread_id": "conversation_id"
}
```

ARIA processes all messages the same way, regardless of platform!

---

## 🚀 Quick Setup Order

1. **Start with Phone/SMS** (Twilio) - Most important
2. **Add Gmail** - For email management
3. **Add Telegram** - Free and easy
4. **Add WhatsApp** - If you use it heavily
5. **Skip Snapchat** - Not officially supported

---

## 📝 Complete `.env` Configuration

```
# ═══════════════════════════════════════════════════════════════
# PHONE (Twilio)
# ═══════════════════════════════════════════════════════════════
TWILIO_ACCOUNT_SID=
TWILIO_AUTH_TOKEN=
TWILIO_PHONE_NUMBER=
OWNER_PHONE=
PUBLIC_BASE_URL=

# ═══════════════════════════════════════════════════════════════
# GMAIL
# ═══════════════════════════════════════════════════════════════
USE_GMAIL=false
GMAIL_CREDENTIALS_FILE=credentials.json
GMAIL_TOKEN_FILE=token.json
GMAIL_WATCH_LABEL=INBOX

# ═══════════════════════════════════════════════════════════════
# WHATSAPP (via Twilio)
# ═══════════════════════════════════════════════════════════════
USE_WHATSAPP=false
TWILIO_WHATSAPP_NUMBER=

# ═══════════════════════════════════════════════════════════════
# TELEGRAM
# ═══════════════════════════════════════════════════════════════
USE_TELEGRAM=false
TELEGRAM_BOT_TOKEN=
TELEGRAM_CHAT_ID=

# ═══════════════════════════════════════════════════════════════
# AI SETTINGS
# ═══════════════════════════════════════════════════════════════
USE_HUGGINGFACE=true
AGENT_NAME=ARIA
USER_NAME=Mohammed
```

---

## 🎯 Recommended Approach

**Start simple, add platforms one at a time:**

1. **Week 1:** Get phone calls working with Twilio
2. **Week 2:** Add Gmail integration
3. **Week 3:** Add Telegram (free!)
4. **Week 4:** Add WhatsApp if needed

This way you can test each platform and make sure it works perfectly!

---

## ⚡ Priority Order

| Priority | Platform | Reason |
|----------|----------|--------|
| 1 | Phone/SMS | Most professional, works for everyone |
| 2 | Gmail | Essential for business |
| 3 | Telegram | Free, easy, popular |
| 4 | WhatsApp | Very popular globally |
| 5 | Snapchat | Not recommended (no API) |

---

**Ready to start? Begin with Twilio for phone calls, then add Gmail!**