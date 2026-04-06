# Android Setup with Tasker

This guide walks you through setting up ARIA on Android using Tasker for full phone automation.

## Prerequisites

1. **Install Tasker** from Google Play Store
2. **Install AutoNotification plugin** (for reading notifications)
3. **Install AutoInput plugin** (for app control)
4. **Enable Accessibility Services** for both plugins

## Step 1: Create ARIA Profile

1. Open Tasker
2. Tap "+" to create a new Profile
3. Select "Event" > "Voice" > "Recognize"
4. Set "Hey ARIA" as the phrase to recognize
5. Tap the back button to create the profile

## Step 2: Create ARIA Tasks

### Task 1: Message Screening
```
Action: AutoNotification > Read
Parameters: Filter by package (com.whatsapp, com.facebook.orca, etc.)
Condition: If message contains urgent keywords
Action: Notify user
```

### Task 2: Call Handling
```
Action: Phone > Get Call Details
Condition: If unknown number
Action: AutoInput > Answer Call
Action: Say "Who is calling?"
Action: AutoInput > Hang Up
```

### Task 3: App Automation
```
Action: App > Launch App
Parameters: Calendar, Weather, News
Condition: When "morning routine" phrase detected
```

### Task 4: Notification Filtering
```
Action: AutoNotification > Read
Condition: Filter by priority
Action: Show notification or batch summary
```

## Step 3: Set Up Variables

Create global variables in Tasker:
- `%ARIA_Mode` (PHONE/AGENT)
- `%Focus_Hours` (ON/OFF)
- `%VIP_Contacts` (list)
- `%Bedtime_Mode` (ON/OFF)

## Step 4: Integration with AI

For actual AI integration, you'll need:
1. **HTTP Request** actions to call AI APIs
2. **JSON Parse** to process responses
3. **Text-to-Speech** for voice responses

Example HTTP Request:
```
Action: HTTP Request
URL: https://api.openai.com/v1/chat/completions
Method: POST
Headers: Authorization: Bearer YOUR_API_KEY
Body: {"model": "gpt-4", "messages": [{"role": "user", "content": "%MSG"}]}
```

## Advanced Features

### Ghost Mode
Create a profile that:
- Sets Do Not Disturb
- Auto-replies with "Currently unavailable"
- Logs all notifications
- Restores normal mode when triggered

### Contact Tiers
Use Tasker's "If" conditions to check:
```
If %Contact_Name in %VIP_Contacts
    Action: Immediate notification
Else If %Contact_Name in %Known_Contacts
    Action: Batch summary
Else
    Action: Silent mode
```

## Troubleshooting

### Permissions Issues
- Ensure all accessibility services are enabled
- Check notification access permissions
- Verify overlay permissions for AutoInput

### Performance Issues
- Limit the number of monitored apps
- Use efficient regex patterns
- Set reasonable polling intervals

### AI Integration Issues
- Check API key validity
- Monitor rate limits
- Implement error handling

## Security Considerations

- Never store API keys in plain text
- Use Tasker's secure storage for sensitive data
- Implement authentication for critical actions
- Log all AI interactions for review

## Next Steps

1. Test each module individually
2. Create custom voice commands
3. Set up emergency overrides
4. Monitor and optimize performance
5. Consider using Termux for advanced scripting