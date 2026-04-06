# ARIA iOS Shortcuts Setup

## Quick Setup

### 1. Create Main ARIA Shortcut

Open Shortcuts app → Create new shortcut → Add actions:

```
Text > "Hey ARIA"
→ Ask for Input > "What do you need?"
→ Get Contents of URL
   URL: https://YOUR_SERVER/webhook
   Method: POST
   Headers: Content-Type: application/json
   Body: {"action": "voice_command", "command": "%ASKEDINPUT"}
→ If %JSON contains "reply"
   Speak Text > %JSON["reply"]
```

### 2. Auto-reply to Messages

Create Automation → Message → Received → Add:
```
Get Contents of URL
   URL: https://YOUR_SERVER/incoming-sms
   Method: POST
   Body: {"From": "%SMSENDER", "Body": "%SMSBODY"}
→ If %JSON contains "reply"
   Send Message > %JSON["reply"] to %SMSENDER
```

### 3. Call Screening

Create Automation → Phone → Incoming Call → Add:
```
Get URL Contents
   URL: https://YOUR_SERVER/webhook
   Method: POST
   Body: {"action": "screen_call", "caller": "%CALLERNAME"}
→ If %JSON["action"] == "block"
   End Call
→ Else
   Speak Text > "%JSON['message']"
```

### 4. Morning Routine

Create Personal Automation → Time → 7:00 AM → Add:
```
Get Contents of URL
   URL: https://YOUR_SERVER/api/status
→ Get Contents of URL
   URL: https://weather-api.com/forecast
→ Show Notification > "Good morning! Weather: %WEATHER"
```

## Shortcut Actions Reference

| Action | URL | Body |
|--------|-----|------|
| Send SMS | POST /api/send-sms | {"phone": "+123...", "message": "..."} |
| Get Status | GET /api/status | - |
| Voice Command | POST /webhook | {"action": "voice_command", "command": "..."} |
| Emergency | POST /webhook | {"action": "trigger_emergency", "details": "..."} |

## Variables to Set

Create these variables in Shortcuts:
- `ARIA_SERVER` = "https://your-server.com"
- `USER_PHONE` = "+1234567890"
- `VIP_CONTACTS` = "Mom,Dad,Boss"

## Testing

1. Run the shortcut manually
2. Check server logs at /api/status
3. Enable notifications for each automation

## Troubleshooting

- **URL not working**: Use ngrok for local testing
- **Actions not running**: Check "Allow Untrusted Shortcuts" in Settings
- **Siri not responding**: Re-record Siri phrase in shortcut settings