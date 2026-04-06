// ARIA Server - Backend Bridge for Phone Automation
// Node.js server to handle AI communication and phone control

const express = require('express');
const cors = require('cors');
const axios = require('axios');
const path = require('path');
const fs = require('fs');

const app = express();
const PORT = process.env.PORT || 3000;

// Load environment variables
require('dotenv').config();

// Middleware
app.use(cors());
app.use(express.json());
app.use(express.static(path.join(__dirname)));

// Configuration
const config = {
    aiProvider: process.env.AI_PROVIDER || 'anthropic', // 'anthropic', 'openai', 'gemini'
    anthropicApiKey: process.env.ANTHROPIC_API_KEY,
    openaiApiKey: process.env.OPENAI_API_KEY,
    geminiApiKey: process.env.GEMINI_API_KEY,
    webhookSecret: process.env.WEBHOOK_SECRET || 'aria-secret-key'
};

// Memory storage
let memory = {
    conversations: [],
    userPreferences: {},
    sessionLog: []
};

// Load saved memory
function loadMemory() {
    try {
        if (fs.existsSync(path.join(__dirname, 'memory.json'))) {
            const data = fs.readFileSync(path.join(__dirname, 'memory.json'), 'utf8');
            memory = JSON.parse(data);
        }
    } catch (error) {
        console.log('No existing memory found, starting fresh');
    }
}

function saveMemory() {
    fs.writeFileSync(path.join(__dirname, 'memory.json'), JSON.stringify(memory, null, 2));
}

// Initialize
loadMemory();

// Routes

// 1. Flask-compatible endpoints for frontend compatibility
app.get('/api/data', (req, res) => {
    res.json({
        message: "Hello from the Node.js Backend!",
        status: "connected",
        mode: "PHONE_MODE"
    });
});

app.post('/ask', async (req, res) => {
    try {
        const { message } = req.body;
        
        if (!message) {
            return res.status(400).json({
                success: false,
                error: "No message provided"
            });
        }
        
        // Get AI response
        const aiResponse = await getAIResponse(message, []);
        
        // Store conversation
        const conversation = {
            id: Date.now(),
            user: message,
            ai: aiResponse,
            timestamp: new Date().toISOString()
        };
        
        memory.conversations.push(conversation);
        memory.sessionLog.push(`AI Response: ${aiResponse}`);
        saveMemory();
        
        // Parse response for structured format
        const response = parseAIResponse(aiResponse);
        
        res.json({
            success: true,
            response: response
        });
        
    } catch (error) {
        console.error('AI Chat Error:', error);
        res.status(500).json({
            success: false,
            error: 'Failed to get AI response'
        });
    }
});

// 2. AI Communication Endpoint
app.post('/api/ai/chat', async (req, res) => {
    try {
        const { message, context = [] } = req.body;
        
        // Get AI response
        const aiResponse = await getAIResponse(message, context);
        
        // Store conversation
        const conversation = {
            id: Date.now(),
            user: message,
            ai: aiResponse,
            timestamp: new Date().toISOString()
        };
        
        memory.conversations.push(conversation);
        memory.sessionLog.push(`AI Response: ${aiResponse}`);
        saveMemory();
        
        res.json({
            success: true,
            response: aiResponse,
            conversationId: conversation.id
        });
        
    } catch (error) {
        console.error('AI Chat Error:', error);
        res.status(500).json({
            success: false,
            error: 'Failed to get AI response'
        });
    }
});

// 2. Phone Control Endpoints
app.post('/api/phone/send-message', async (req, res) => {
    try {
        const { number, message } = req.body;
        
        // This would integrate with your phone's messaging system
        // For now, we'll simulate it
        const result = await simulateSendMessage(number, message);
        
        memory.sessionLog.push(`Sent message to ${number}: ${message}`);
        saveMemory();
        
        res.json({
            success: true,
            result
        });
        
    } catch (error) {
        console.error('Send Message Error:', error);
        res.status(500).json({
            success: false,
            error: 'Failed to send message'
        });
    }
});

app.post('/api/phone/screen-call', async (req, res) => {
    try {
        const { number, name } = req.body;
        
        // Get AI to decide what to do with the call
        const aiDecision = await getCallDecision(number, name);
        
        memory.sessionLog.push(`Call screening for ${name} (${number}): ${aiDecision}`);
        saveMemory();
        
        res.json({
            success: true,
            decision: aiDecision
        });
        
    } catch (error) {
        console.error('Call Screening Error:', error);
        res.status(500).json({
            success: false,
            error: 'Failed to screen call'
        });
    }
});

app.post('/api/phone/open-app', async (req, res) => {
    try {
        const { appName } = req.body;
        
        // This would trigger your phone to open the app
        const result = await simulateOpenApp(appName);
        
        memory.sessionLog.push(`Opened app: ${appName}`);
        saveMemory();
        
        res.json({
            success: true,
            result
        });
        
    } catch (error) {
        console.error('Open App Error:', error);
        res.status(500).json({
            success: false,
            error: 'Failed to open app'
        });
    }
});

app.post('/api/phone/set-focus-mode', async (req, res) => {
    try {
        const { enabled, duration } = req.body;
        
        // This would set your phone's focus mode
        const result = await simulateSetFocusMode(enabled, duration);
        
        memory.sessionLog.push(`Focus mode ${enabled ? 'enabled' : 'disabled'} for ${duration} minutes`);
        saveMemory();
        
        res.json({
            success: true,
            result
        });
        
    } catch (error) {
        console.error('Focus Mode Error:', error);
        res.status(500).json({
            success: false,
            error: 'Failed to set focus mode'
        });
    }
});

// 3. Configuration Endpoints
app.get('/api/config', (req, res) => {
    res.json({
        success: true,
        config: {
            aiProvider: config.aiProvider,
            hasAnthropicKey: !!config.anthropicApiKey,
            hasOpenAIKey: !!config.openaiApiKey,
            hasGeminiKey: !!config.geminiApiKey,
            userPreferences: memory.userPreferences
        }
    });
});

app.post('/api/config/preferences', (req, res) => {
    try {
        const { preferences } = req.body;
        memory.userPreferences = { ...memory.userPreferences, ...preferences };
        saveMemory();
        
        res.json({
            success: true,
            preferences: memory.userPreferences
        });
        
    } catch (error) {
        console.error('Config Error:', error);
        res.status(500).json({
            success: false,
            error: 'Failed to update preferences'
        });
    }
});

// 4. Memory Management
app.get('/api/memory', (req, res) => {
    res.json({
        success: true,
        memory: {
            conversations: memory.conversations.slice(-50), // Last 50 conversations
            sessionLog: memory.sessionLog.slice(-100), // Last 100 log entries
            userPreferences: memory.userPreferences
        }
    });
});

app.delete('/api/memory/clear', (req, res) => {
    try {
        memory.conversations = [];
        memory.sessionLog = [];
        saveMemory();
        
        res.json({
            success: true,
            message: 'Memory cleared'
        });
        
    } catch (error) {
        console.error('Memory Clear Error:', error);
        res.status(500).json({
            success: false,
            error: 'Failed to clear memory'
        });
    }
});

// 5. Webhook Receiver (for phone -> server communication)
app.post('/webhook/phone', (req, res) => {
    try {
        const { type, data } = req.body;
        
        // Verify webhook secret
        if (req.headers['x-webhook-secret'] !== config.webhookSecret) {
            return res.status(401).json({ success: false, error: 'Invalid webhook secret' });
        }
        
        // Handle different webhook types
        switch (type) {
            case 'incoming_message':
                handleIncomingMessage(data);
                break;
            case 'incoming_call':
                handleIncomingCall(data);
                break;
            case 'notification':
                handleNotification(data);
                break;
            default:
                console.log('Unknown webhook type:', type);
        }
        
        res.json({ success: true });
        
    } catch (error) {
        console.error('Webhook Error:', error);
        res.status(500).json({
            success: false,
            error: 'Webhook processing failed'
        });
    }
});

// Helper Functions

async function getAIResponse(message, context) {
    const systemPrompt = fs.readFileSync(path.join(__dirname, 'ARIA_System_Prompt.txt'), 'utf8');
    
    const messages = [
        { role: 'system', content: systemPrompt },
        ...context.map(msg => ({ role: msg.role, content: msg.content })),
        { role: 'user', content: message }
    ];
    
    switch (config.aiProvider) {
        case 'anthropic':
            return await getAnthropicResponse(messages);
        case 'openai':
            return await getOpenAIResponse(messages);
        case 'gemini':
            return await getGeminiResponse(messages);
        default:
            throw new Error('Invalid AI provider');
    }
}

async function getAnthropicResponse(messages) {
    const response = await axios.post('https://api.anthropic.com/v1/messages', {
        model: 'claude-3-sonnet-20240229',
        max_tokens: 1000,
        messages: messages
    }, {
        headers: {
            'x-api-key': config.anthropicApiKey,
            'anthropic-version': '2023-06-01',
            'content-type': 'application/json'
        }
    });
    
    return response.data.content[0].text;
}

async function getOpenAIResponse(messages) {
    const response = await axios.post('https://api.openai.com/v1/chat/completions', {
        model: 'gpt-4',
        messages: messages,
        max_tokens: 1000
    }, {
        headers: {
            'Authorization': `Bearer ${config.openaiApiKey}`,
            'Content-Type': 'application/json'
        }
    });
    
    return response.data.choices[0].message.content;
}

async function getGeminiResponse(messages) {
    // Gemini API implementation would go here
    throw new Error('Gemini API not yet implemented');
}

async function getCallDecision(number, name) {
    // Use AI to decide what to do with the call
    const decisionPrompt = `Decide what to do with an incoming call from ${name} (${number}). 
    Current user preferences: ${JSON.stringify(memory.userPreferences)}
    Respond with one of: "answer", "send_to_voicemail", "block", or "ask_who_is_calling"`;
    
    return await getAIResponse(decisionPrompt, []);
}

// Simulation functions (replace with actual phone integration)
async function simulateSendMessage(number, message) {
    console.log(`SIMULATION: Sending message to ${number}: ${message}`);
    return { status: 'sent', timestamp: new Date().toISOString() };
}

async function simulateOpenApp(appName) {
    console.log(`SIMULATION: Opening app: ${appName}`);
    return { status: 'opened', app: appName, timestamp: new Date().toISOString() };
}

async function simulateSetFocusMode(enabled, duration) {
    console.log(`SIMULATION: Setting focus mode ${enabled ? 'on' : 'off'} for ${duration} minutes`);
    return { status: enabled ? 'enabled' : 'disabled', duration };
}

function handleIncomingMessage(data) {
    console.log('Incoming message:', data);
    memory.sessionLog.push(`Incoming message: ${data.sender} - ${data.content}`);
    saveMemory();
}

function handleIncomingCall(data) {
    console.log('Incoming call:', data);
    memory.sessionLog.push(`Incoming call: ${data.number} (${data.name})`);
    saveMemory();
}

function handleNotification(data) {
    console.log('Notification:', data);
    memory.sessionLog.push(`Notification: ${data.app} - ${data.title}`);
    saveMemory();
}

// Parse AI response for structured format
function parseAIResponse(aiResponse) {
    // Try to extract structured information from AI response
    const response = {
        spoken_reply: aiResponse,
        action: "None",
        mode: "PHONE_MODE"
    };
    
    // Look for action indicators in the response
    const actionPatterns = {
        "Check messages": /check.*message/i,
        "Send text": /send.*text|text.*send/i,
        "Set reminder": /set.*reminder|reminder/i,
        "Open app": /open.*app|launch.*app/i,
        "Start routine": /start.*routine|run.*routine/i,
        "Enable ghost mode": /enable.*ghost|ghost.*mode/i
    };
    
    for (const [action, pattern] of Object.entries(actionPatterns)) {
        if (pattern.test(aiResponse)) {
            response.action = action;
            break;
        }
    }
    
    // Look for mode indicators
    if (/agent.*mode/i.test(aiResponse)) {
        response.mode = "AGENT_MODE";
    } else if (/phone.*mode/i.test(aiResponse)) {
        response.mode = "PHONE_MODE";
    }
    
    return response;
}

// Start server
app.listen(PORT, () => {
    console.log(`ARIA Server running on http://localhost:${PORT}`);
    console.log(`AI Provider: ${config.aiProvider}`);
});

module.exports = app;