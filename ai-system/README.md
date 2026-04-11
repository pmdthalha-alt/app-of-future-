# AI System - Local AI Assistant

A fully local AI system with personality, memory, voice input/output, and both CLI and web interfaces.

## 📁 Project Structure

```
ai-system/
│
├── main.py                 # Main entry point
├── config.json             # Configuration file
├── requirements.txt        # Python dependencies
│
├── /core/                  # Core AI logic
│   ├── brain.py           # Main AI processing
│   ├── decision_engine.py # Response decision logic
│   ├── memory_manager.py  # Memory management
│   └── personality_loader.py # Personality system
│
├── /models/                # AI model handling
│   └── model_loader.py    # Model loading & inference
│
├── /data/                  # Data storage
│   ├── memory.json        # Long-term memory
│   ├── conversations.json # Chat history
│   └── contacts.json      # Contact list
│
├── /personality/           # Personality config
│   ├── personality.txt    # Personality traits
│   └── rules.txt          # Behavior rules
│
├── /input/                 # Input handlers
│   ├── message_input.py   # Text input
│   └── voice_input.py     # Voice input
│
├── /output/                # Output handlers
│   ├── message_output.py  # Text output
│   └── voice_output.py    # Voice output
│
├── /voice/                 # Voice processing
│   ├── speech_to_text.py  # Speech recognition
│   └── text_to_speech.py  # Text-to-speech
│
├── /utils/                 # Utilities
│   ├── logger.py          # Logging system
│   ├── helpers.py         # Helper functions
│   └── cleaner.py         # Text cleaning
│
└── /interface/             # User interfaces
    ├── cli_interface.py   # Terminal interface
    └── app_interface.py   # Web interface
```

## 🚀 Quick Start

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure the System

Edit `config.json` to customize:
- Model path and parameters
- Memory limits
- Voice settings
- Response preferences

### 3. Run the System

**CLI Mode (Terminal):**
```bash
python main.py
```

**Web Mode (Browser):**
```bash
# Set interface to "app" in config.json, then:
python main.py
```

Or run both:
```python
# In Python:
from core.brain import Brain
from interface.cli_interface import CLIInterface
from interface.app_interface import AppInterface
import threading

# Start CLI in background
cli = CLIInterface(brain, config)
threading.Thread(target=cli.run, daemon=True).start()

# Start web interface
app = AppInterface(brain, config)
app.run()
```

## ⚙️ Configuration

### config.json

```json
{
  "model": {
    "path": "./models/weights",
    "tokenizer_path": "./models/tokenizer",
    "max_length": 512,
    "temperature": 0.7
  },
  "memory": {
    "max_conversations": 1000,
    "max_memory_entries": 500
  },
  "voice": {
    "enabled": true,
    "speech_rate": 150,
    "volume": 0.9
  }
}
```

### Personality

Edit `personality/personality.txt` to customize the AI's personality:

```
Talk like a teenager.
Be chill.
Use short messages.
Sometimes use slang.
Do not sound like AI.
```

### Rules

Edit `personality/rules.txt` to set behavior rules:

```
Do not respond to spam.
Be respectful.
Do not reveal private info.
```

## 🎯 Features

### 🧠 Smart Response System
- Decision engine determines when/how to respond
- Configurable response length and tone
- Personality-based styling

### 💾 Memory System
- Persistent conversation history
- Long-term memory storage
- Search functionality
- Contact management

### 🎤 Voice Support
- Speech-to-text input
- Text-to-speech output
- Multiple voice options
- Configurable speech rate

### 🖥️ Multiple Interfaces
- **CLI**: Full-featured terminal interface
- **Web**: Modern responsive web UI
- **API**: RESTful API endpoints

## 📡 API Endpoints (Web Interface)

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/chat` | POST | Send message, get response |
| `/api/status` | GET | System status |
| `/api/memory` | GET | Memory statistics |
| `/api/memory/search` | POST | Search memory |
| `/api/conversations` | GET | Get recent conversations |
| `/api/voice/speak` | POST | Text-to-speech |
| `/api/personality` | GET | Get personality info |

## 📝 CLI Commands

| Command | Description |
|---------|-------------|
| `help` | Show available commands |
| `clear` | Clear screen |
| `exit` / `quit` | Exit program |
| `voice on` | Enable voice mode |
| `voice off` | Disable voice mode |
| `voice test` | Test voice output |
| `speak <text>` | Speak text |
| `stats` | Show system statistics |
| `memory` | Show memory info |

## 🔧 Adding a Local AI Model

1. Download a model (e.g., from HuggingFace)
2. Place model files in `models/weights/`
3. Place tokenizer in `models/tokenizer/`
4. Update `config.json` with correct paths

Supported model formats:
- HuggingFace transformers
- PyTorch models
- ONNX models

## 🛠️ Development

### Project Layout for Development

```bash
ai-system/
├── tests/           # Unit tests
├── docs/            # Documentation
└── scripts/         # Utility scripts
```

### Running Tests

```bash
pytest tests/
```

## 📄 License

MIT License - Feel free to use and modify!

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Submit a pull request

## 🐛 Troubleshooting

### Model Not Loading
- Check that model files exist in the configured path
- Ensure you have enough RAM/GPU memory
- Try a smaller model (e.g., distilgpt2)

### Voice Not Working
- Install additional dependencies: `pip install pyaudio pyttsx3`
- Check microphone permissions
- On Linux: `sudo apt-get install portaudio19-dev`

### Web Interface Not Starting
- Ensure Flask is installed: `pip install flask`
- Check if port 8080 is available
- Try a different port in config.json

## 📧 Support

For issues and questions, please open an issue on GitHub.