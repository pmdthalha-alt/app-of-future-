# ARIA API Reference

## Overview
Complete API documentation for the ARIA AI Phone Agent with voice, SMS, and phone automation.

## Base URL
`https://your-server.com` (or `http://localhost:5000` for local)

---

## API Endpoints

### Status
```
GET /api/status
```
Returns server status, counts, mode.

**Response:**
```json
{
  "status": "running",
  "mode": "PHONE_MODE",
  "calls_handled": 15,
  "messages_received": 23,
  "emergency_calls": 2,
  "is_bedtime": false,
  "is_focus": true
}
```

### Test AI
```
POST /api/test-ai
Body: {"message": "Hello, who is this?"}
```
Test AI without making a real call.

### Settings
```
GET /api/settings
POST /api/settings
Body: {"name": "Mohammed", "vip_contacts": ["Mom", "Dad"], "bedtime_mode": {"enabled": true}}
```
Get or update user profile.

### Mode Switch
```
POST /api/mode
Body: {"mode": "AGENT_MODE"}  // or "PHONE_MODE"
```

### Send SMS
```
POST /api/send-sms
Body: {"phone": "+1234567890", "message": "Hello!"}
```

### Make Call
```
POST /api/dial
Body: {"phone_number": "+1234567890"}
```

### Webhook (for Tasker/Shortcuts)
```
POST /webhook
```
| Action | Body |
|--------|------|
| get_status | `{"action": "get_status"}` |
| send_message | `{"action": "send_message", "to": "+123...", "message": "..."}` |
| trigger_emergency | `{"action": "trigger_emergency", "details": "..."}` |
| screen_call | `{"action": "screen_call", "caller": "+123..."}` |
| command | `{"action": "get_next_action", "command": "call mom"}` |

---

## Twilio Webhooks

Configure these in Twilio Console → Your Phone Number:

| Endpoint | URL | Purpose |
|----------|-----|---------|
| Voice | `/incoming-call` | When someone calls |
| Messaging | `/incoming-sms` | When someone texts |
| Status | `/call-status` | Call status updates |

---

## AI Response Format

```json
{
  "reply": "what ARIA says",
  "action": "continue/end/take_message/emergency",
  "is_emergency": true/false,
  "is_spam": true/false,
  "caller_intent": "what they want",
  "message_for_mohammed": "note if needed"
}
```