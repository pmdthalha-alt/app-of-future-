# iOS Setup with Shortcuts

This guide walks you through setting up ARIA on iOS using Shortcuts for phone automation.

## Prerequisites

1. **Enable Untrusted Shortcuts**
   - Go to Settings > Shortcuts
   - Toggle on "Allow Untrusted Shortcuts"

2. **Install Required Apps**
   - Shortcuts (built-in)
   - Any apps you want ARIA to control

## Step 1: Create ARIA Shortcut

1. Open Shortcuts app
2. Tap "+" to create a new shortcut
3. Tap "Add Action"
4. Search for "Hey ARIA" or set up voice trigger
5. Add "Run Shortcut" action

## Step 2: Basic ARIA Actions

### Message Screening
```
Action: Get Latest Messages
Condition: If sender is VIP
Action: Show Notification
Else: Add to Summary List
```

### Call Handling
```
Action: Get Incoming Call Details
Condition: If unknown number
Action: Set Variable "Caller_Name" to "Unknown"
Action: Show Notification "Unknown caller"
```

### App Automation
```
Action: Open App
Parameters: Calendar, Weather, News
Condition: When "morning routine" detected
```

### Notification Filtering
```
Action: Get Notifications
Filter: By app and priority
Action: Show or Batch Summary
```

## Step 3: Siri Integration

1. **Set Up Siri Phrase**
   - In Shortcut details, tap "Settings"
   - Set "Add to Siri" with "Hey ARIA"

2. **Voice Commands**
   ```
   "Hey ARIA, switch to Agent Mode"
   "Hey ARIA, check my messages"
   "Hey ARIA, open calendar"
   ```

## Step 3: Advanced Features

### HTTP Requests for AI Integration
```
Action: Get Contents of URL
URL: https://api.openai.com/v1/chat/completions
Method: POST
Headers: Authorization: Bearer YOUR_API_KEY
Body: {"model": "gpt-4", "messages": [{"role": "user", "content": "Your message"}]}
```

### Variables and State
```
Action: Set Variable
Name: ARIA_Mode
Value: "PHONE" or "AGENT"

Action: Get Variable
Name: ARIA_Mode
```

### Conditional Logic
```
If Variable ARIA_Mode equals "AGENT"
    Action: Run Agent Tasks
Else
    Action: Run Phone Mode Tasks
```

## Step 4: Automation Setup

### Time-Based Automation
```
Create Personal Automation
Trigger: Time of Day
Action: Set Focus Mode
Action: Send Summary
```

### App-Based Automation
```
Create Personal Automation
Trigger: App Opened/Closed
Action: Log Activity
Action: Update Status
```

## Step 5: Ghost Mode

Create a shortcut that:
```
Action: Set Focus Mode to "Do Not Disturb"
Action: Send Auto-Reply Message
Action: Log All Notifications
Action: Wait for Trigger
Action: Restore Normal Mode
```

## Advanced iOS Features

### Shortcuts with JavaScript
For complex logic, use JavaScript actions:
```
Action: Run JavaScript on Website
Script: 
```
javascript
const mode = getVariable("ARIA_Mode");
if (mode === "AGENT") {
  return "Running in Agent Mode";
} else {
  return "Running in Phone Mode";
}
```

### Integration with Other Apps
```
Action: Get Contents of URL
URL: https://your-server.com/aria-webhook
Method: POST
Body: {"action": "screen_call", "number": "%PHONE_NUMBER"}
```

## Troubleshooting

### Siri Not Responding
- Check Siri settings
- Ensure "Hey ARIA" is properly set
- Restart Siri

### Shortcuts Not Running
- Check internet connection
- Verify app permissions
- Check for iOS updates

### HTTP Requests Failing
- Verify API keys
- Check URL format
- Monitor rate limits

## Security Considerations

- Use secure storage for API keys
- Implement authentication
- Log all actions
- Set up emergency overrides

## Limitations on iOS

- Cannot fully replace system behavior
- Limited background execution
- Requires user interaction for many actions
- No direct app control like Android

## Next Steps

1. Test each shortcut individually
2. Create custom Siri phrases
3. Set up emergency overrides
4. Monitor and optimize performance
5. Consider using Shortery for advanced features