# ARIA Phase 1 - Personal AI Phone Agent

This is the foundational Flask server for ARIA (Adaptive Remote Intelligence Agent), Mohammed's personal phone agent.

## 🎯 Phase 1: Building the Brain

This phase focuses on creating the core AI logic and server infrastructure before adding UI components.

## 🚀 Quick Start

### 1. Install Dependencies
```bash
cd flask_app_phase1
pip install -r requirements.txt
npm install
```

### 2. Configure Environment
Create a `.env` file with your API keys:
```bash
OPENAI_API_KEY=your_openai_api_key_here
TWILIO_ACCOUNT_SID=your_twilio_account_sid_here
ELEVENLABS_API_KEY=your_elevenlabs_api_key_here
```

### 3. Run the Server
**Option A: Flask Server (Port 5000)**
```bash
python main.py
```

**Option B: Node.js Server (Port 3000)**
```bash
npm start
```

**Option C: Development Mode**
```bash
npm run dev  # Uses nodemon for auto-restart
```

## 📋 API Endpoints

### Flask Server (Port 5000)

#### GET /
Returns basic server information and current mode.

**Response:**
```json
{
  "name": "ARIA - Adaptive Remote Intelligence Agent",
  "version": "1.0.0",
  "status": "running",
  "mode": "PHONE_MODE"
}
```

#### POST /ask
Main endpoint for ARIA interaction.

**Request:**
```json
{
  "message": "Check my messages"
}
```

**Response:**
```json
{
  "success": true,
  "response": {
    "spoken_reply": "I've checked your messages. You have 3 new messages from Sarah, John, and your boss.",
    "action": "Check messages",
    "mode": "PHONE_MODE"
  }
}
```

#### GET /api/data
Test connection endpoint.

**Response:**
```json
{
  "message": "Hello from the Flask Backend!",
  "status": "connected",
  "mode": "PHONE_MODE"
}
```

### Node.js Server (Port 3000)

#### GET /api/test
Test Node.js server functionality.

**Response:**
```json
{
  "message": "Node.js server is running",
  "timestamp": "2024-01-01T00:00:00.000Z",
  "status": "active"
}
```

#### GET /api/health
System health check.

**Response:**
```json
{
  "status": "healthy",
  "uptime": 123.45,
  "memory": {
    "rss": 52428800,
    "heapTotal": 25165824,
    "heapUsed": 18874368,
    "external": 8192
  },
  "nodeVersion": "v18.17.0"
}
```

## 🧠 ARIA System Prompt

ARIA is defined as:
- **Concise and tactical** - No unnecessary explanations
- **Adaptive** - Can switch between Phone Mode and Agent Mode
- **Privacy-focused** - Never accesses banking or shares location without confirmation
- **Structured responses** - Always returns JSON with spoken_reply, action, and mode

The system prompt is loaded from `ARIA_System_Prompt.txt` file for easy customization.

## 🔄 System Modes

- **PHONE_MODE**: Filters calls/messages, summarizes notifications
- **AGENT_MODE**: Full control of phone functions, handles calls autonomously

## 🎮 Testing the API

### Flask Server
```bash
curl -X POST http://localhost:3000/ask \
  -H "Content-Type: application/json" \
  -d '{"message": "Check my messages"}'
```

### Node.js Server
```bash
curl http://localhost:3000/api/test
curl http://localhost:3000/api/health
```

Or use a tool like Postman to send POST requests to `/ask` with JSON body.

## 📦 Dependencies

### Python (Flask)
- **Flask**: Web framework
- **Flask-CORS**: Cross-origin resource sharing
- **OpenAI**: AI model integration
- **python-dotenv**: Environment variable management
- **requests**: HTTP client library

### Node.js
- **express**: Web framework
- **cors**: Cross-origin resource sharing
- **dotenv**: Environment variable management
- **nodemon**: Development tool for auto-restart

## 🌐 Web Interface

The system includes a complete web interface:
- **URL**: `http://localhost:3000` (Flask) or `http://localhost:3000` (Node.js)
- **Features**: Terminal-style log, command input, status indicators, quick actions
- **Voice Input**: Ctrl+V for voice commands
- **Mode Switching**: Ctrl+M to toggle modes
- **Log Management**: Ctrl+L to clear logs

## 🔮 Next Phases

- **Phase 2**: Add web interface (HTML/CSS/JS)
- **Phase 3**: Integrate Twilio for phone calls
- **Phase 4**: Add ElevenLabs for voice responses
- **Phase 5**: Connect to phone automation (Tasker/Shortcuts)

## 🛠️ Development

The `execute_command()` function is currently a placeholder that prints actions to console. In future phases, this will connect to actual phone automation systems.

## 📝 Notes

- **Flask Server**: Runs on port 5000 by default
- **Node.js Server**: Runs on port 3000 by default
- **Debug mode**: Enabled for development
- **Environment variables**: Loaded from `.env` file
- **OpenAI API key**: Required to run the server
- **CORS enabled**: Both servers support cross-origin requests

## 🚀 Production Deployment

### Environment Variables
```bash
FLASK_ENV=production
FLASK_DEBUG=False
NODE_ENV=production
PORT=5000  # or 3000 for Node.js
```

### Process Management
```bash
# Using PM2 for Node.js
npm install -g pm2
pm2 start server.js --name "aria-node"

# Using Gunicorn for Flask
pip install gunicorn
gunicorn main:app -w 4 -b 0.0.0.0:5000
```

## 🤝 Contributing

This is a personal project for Mohammed's phone automation. Contributions welcome for general improvements!

## 🐛 Troubleshooting

### Common Issues
1. **Port already in use**: Change PORT in `.env` or kill existing processes
2. **Missing API keys**: Check `.env` file and environment variables
3. **CORS errors**: Ensure Flask-CORS is properly configured
4. **Python/Node.js version**: Check compatibility in `package.json` and requirements

### Debug Commands
```bash
# Check Python version
python --version

# Check Node.js version
node --version

# Check installed packages
pip list
npm list

# Test API endpoints
curl http://localhost:3000/api/data
curl http://localhost:3000/api/test
```
