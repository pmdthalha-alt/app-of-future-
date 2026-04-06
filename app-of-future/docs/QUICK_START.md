# Quick Start Guide

Get ARIA up and running in minutes!

## 5-Minute Setup

### Step 1: Copy System Prompt (1 minute)
1. Open `ARIA_System_Prompt.txt`
2. Copy all content
3. Paste as system prompt in your AI tool (Claude, GPT-4, Gemini)

### Step 2: Customize Profile (2 minutes)
Edit the USER PERSONA section:
```text
USER PERSONA
- Name: [Your Name]
- Focus hours: [Your work hours, e.g., "9 AM - 5 PM"]
- VIP contacts: [Important people, e.g., "Mom, Dad, Sarah"]
- Bedtime mode: [Your sleep hours, e.g., "11 PM - 7 AM"]
```

### Step 3: Set Up Basic Automation (2 minutes)

#### For Android Users:
1. Install Tasker from Play Store
2. Run `scripts/setup_android_tasker.bat`
3. Follow the on-screen instructions

#### For iOS Users:
1. Open Shortcuts app
2. Run `scripts/setup_ios_shortcuts.bat`
3. Follow the on-screen instructions

## Basic Commands

Once set up, try these commands:

### Mode Switching
- "ARIA, switch to Agent Mode"
- "ARIA, switch to Phone Mode"

### Message Management
- "ARIA, check my messages"
- "ARIA, reply to John with 'I'll be there in 10 minutes'"
- "ARIA, summarize my notifications"

### Call Handling
- "ARIA, screen this call"
- "ARIA, who's calling?"
- "ARIA, send to voicemail"

### App Control
- "ARIA, open calendar"
- "ARIA, start morning routine"
- "ARIA, set a timer for 30 minutes"

## Testing Your Setup

### Test Message Screening
1. Send yourself a test message
2. Ask ARIA: "What messages do I have?"
3. Verify it classifies correctly

### Test Call Screening
1. Have someone call you
2. Ask ARIA: "Who's calling?"
3. Verify it answers and reports back

### Test App Automation
1. Say: "ARIA, open my morning apps"
2. Verify it opens calendar, weather, and news

## Common Issues

### AI Not Responding
- Check system prompt is correctly set
- Verify AI tool supports system prompts
- Ensure you're using the correct trigger phrase

### Automation Not Working
- Check app permissions
- Verify accessibility services (Android)
- Ensure "Allow Untrusted Shortcuts" is enabled (iOS)

### Commands Not Recognized
- Use exact trigger phrases
- Speak clearly
- Check internet connection

## Next Steps

1. **Read Platform-Specific Guides**
   - `docs/ANDROID_SETUP.md` for Android users
   - `docs/iOS_SETUP.md` for iOS users

2. **Advanced Features**
   - Set up Ghost Mode
   - Create custom voice commands
   - Configure contact tiers

3. **Optimization**
   - Monitor performance
   - Adjust notification settings
   - Fine-tune privacy rules

## Support

- Check troubleshooting sections in platform guides
- Review system requirements
- Ensure all prerequisites are met

## Getting Help

If you're stuck:
1. Check the troubleshooting sections
2. Review the full README
3. Test each component individually
4. Ask for help in community forums

Remember: Start simple and add complexity gradually!