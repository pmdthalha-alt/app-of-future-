# ARIA iPhone Setup

This setup uses:

- the Flask app in `flask_app/main.py`
- the iPhone page at `/iphone`
- iOS Shortcuts for simple control actions
- Twilio for calls and texts

## Important iPhone Reality Check

Use this setup as an iPhone companion and control panel.

- Safari + Shortcuts can control your ARIA server
- Twilio handles the phone line for AI calls and SMS
- your iPhone can check status, turn the agent on/off, and send commands

If you want ARIA to handle your real personal number, the usual path is to forward your calls to the Twilio number when you want the agent active.

## 1. Open The iPhone Page

In Safari on your iPhone, open:

```text
https://YOUR_SERVER/iphone
```

Then tap:

```text
Share -> Add to Home Screen
```

This gives you a simple app-like control page on your iPhone.

## 2. Shortcut Endpoints

Use these URLs in Shortcuts:

- Status: `https://YOUR_SERVER/api/shortcut/status`
- Toggle: `https://YOUR_SERVER/api/shortcut/toggle`
- Command: `https://YOUR_SERVER/api/shortcut/command`
- Summary: `https://YOUR_SERVER/api/shortcut/summary`

## 3. Shortcut: Toggle ARIA

Create a Shortcut named `ARIA Toggle`.

Actions:

1. `Get Contents of URL`
   URL: `https://YOUR_SERVER/api/shortcut/toggle`
   Method: `POST`
   Request Body: JSON
   JSON:

```json
{
  "enabled": true
}
```

2. `Get Dictionary Value`
   Key: `reply`

3. `Speak Text`
   Text: result from `reply`

Duplicate it and change `enabled` to `false` for an OFF shortcut.

## 4. Shortcut: Ask ARIA

Create a Shortcut named `Ask ARIA`.

Actions:

1. `Ask for Input`
   Prompt: `What do you want ARIA to do?`

2. `Get Contents of URL`
   URL: `https://YOUR_SERVER/api/shortcut/command`
   Method: `POST`
   Request Body: JSON
   JSON:

```json
{
  "command": "Provided Input"
}
```

3. `Get Dictionary Value`
   Key: `reply`

4. `Speak Text`
   Text: result from `reply`

## 5. Shortcut: Check Summary

Create a Shortcut named `ARIA Summary`.

Actions:

1. `Get Contents of URL`
   URL: `https://YOUR_SERVER/api/shortcut/status`
   Method: `GET`

2. `Get Dictionary Value`
   Key: `summary_text`

3. `Show Result`

You can replace `Show Result` with `Speak Text` if you want Siri to read it aloud.

## 6. Twilio Setup

In the ARIA dashboard:

1. Set `Public base URL`
2. Save settings
3. Copy the webhook URLs shown in the dashboard

In Twilio, set:

- Voice webhook -> `/incoming-call`
- Messaging webhook -> `/incoming-sms`
- Status callback -> `/call-status`

## 7. LM Studio Setup

In LM Studio:

1. Load your model
2. Start the local server
3. Make sure it is reachable at:

```text
http://127.0.0.1:1234/v1/chat/completions
```

If your Flask app is on another machine, update the LM Studio URL in the dashboard.

## 8. Recommended iPhone Workflow

Use:

- the iPhone page for everyday control
- `ARIA Toggle` to switch the agent on or off
- `Ask ARIA` for quick spoken commands
- `ARIA Summary` to check what happened

## 9. What This iPhone Setup Does Well

- works from Safari
- can be added to Home Screen
- gives you fast on/off control
- lets Siri Shortcuts talk to your ARIA server
- shows recent calls, messages, and activity

## 10. What Still Must Stay Running

For ARIA to stay alive:

- the Flask server must stay running
- LM Studio must stay running
- Twilio webhooks must reach your server

If your computer turns off, ARIA turns off too.
