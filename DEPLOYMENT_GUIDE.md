# ARIA - Deployment Ready

## Quick Start (Local)
```bash
cd app-of-future
python flask_app/main.py
```
Then open http://localhost:5000

## Access from Phone

### Option 1: ngrok (Recommended for testing)
```bash
# Install ngrok, then:
ngrok http 5000
```

### Option 2: Deploy to Vercel (Free)
```bash
# Already configured! Just push to GitHub and connect to Vercel
```

### Option 3: Deploy to Railway
```bash
# Already configured for Railway!
# See docs/DEPLOY_RAILWAY.md
```

## Pages

| Page | URL | Description |
|------|-----|-------------|
| Main Dashboard | `/` | Full control panel |
| iPhone View | `/iphone` | Mobile-friendly |
| Health Check | `/health` | Server status |

## API Endpoints (for phone automation)

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/shortcut/status` | GET | Get agent status |
| `/api/shortcut/toggle` | POST | Toggle on/off |
| `/api/shortcut/command` | POST | Send command |
| `/incoming-call` | POST | Phone call webhook |
| `/incoming-sms` | POST | SMS webhook |

## Quick Phone Setup

1. Start server with public URL (ngrok)
2. Set "Public base URL" in settings
3. Use webhooks in Macrodroid/Tasker/Shortcuts
4. Open `/iphone` on your phone for mobile control

## Troubleshooting

- Server won't start? Run: `pip install -r requirements.txt`
- AI not responding? Custom AI is built-in - no external servers needed!
- Can't connect from phone? Use ngrok to expose local server

## What's Included

- ✓ Custom AI engine (no external servers)
- ✓ Colorful mobile interface
- ✓ Agent control from phone
- ✓ Call/SMS handling
- ✓ Contact management
- ✓ Activity logging

---
**100% FREE - No paid services required!**
