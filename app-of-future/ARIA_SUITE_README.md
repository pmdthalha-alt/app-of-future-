# ARIA Suite - Custom Software Components

This directory contains custom software components that integrate with your ARIA phone agent project.

## Components

### 1. Python API Wrapper (`aria_client/`)
Python library for programmatic access to ARIA.

**Setup:**
```bash
cd aria_client
pip install -e .
```

**Usage:**
```python
from aria_client import AriaClient

client = AriaClient("http://localhost:5000")
client.toggle_agent(True)
status = client.get_status()
contacts = client.get_contacts()
```

---

### 2. CLI Tool (`aria_cli/`)
Command-line interface for ARIA.

**Setup:**
```bash
cd aria_cli
pip install -e .
```

**Usage:**
```bash
aria status              # Show agent status
aria toggle on           # Turn agent on
aria list-contacts       # List contacts
aria list-calls          # List recent calls
aria ask "Hello"         # Test AI
aria export --format csv # Export data
```

---

### 3. Desktop App (`aria-desktop/`)
Tauri-based desktop application (Rust + React).

**Prerequisites:**
- Node.js 18+
- Rust (latest stable)
- npm

**Setup:**
```bash
cd aria-desktop
npm install
```

**Run:**
```bash
npm run dev
```

**Build:**
```bash
npm run build
```

**Features:**
- System tray (runs in background)
- Native notifications
- Full dashboard control
- Contact management

---

### 4. Mobile App (`aria-mobile/`)
Flutter mobile app for iOS and Android.

**Prerequisites:**
- Flutter SDK 3.0+
- Dart 3.0+

**Setup:**
```bash
cd aria-mobile
flutter pub get
```

**Run:**
```bash
flutter run
```

**Build APK:**
```bash
flutter build apk
```

**Build iOS:**
```bash
flutter build ios
```

**Features:**
- Agent control (toggle on/off)
- View calls and messages
- Manage contacts
- Test AI
- Webhook URL display

---

### 5. Enhanced Dashboard (`flask_app/templates/`)
Enhanced web dashboard with dark/light themes.

**Usage:**
The enhanced styles are in `style_enhanced.css`. To use:
1. Copy to `flask_app/static/css/`
2. Or include in base template

---

## Connecting All Components

All components connect to your ARIA server at:
- **Default:** `http://localhost:5000`
- **Production:** Your public URL (with ngrok/tunnel)

### Start ARIA Server First
```bash
cd app-of-future
python flask_app/main.py
```

Then use any component:
- CLI: `aria status`
- Desktop: Run the app
- Mobile: Enter server URL in settings

---

## API Endpoints Used

| Endpoint | Method | Purpose |
|----------|--------|---------|
| `/api/status` | GET | Agent status & stats |
| `/api/toggle-agent` | POST | Enable/disable agent |
| `/api/contacts` | GET/POST | List/add contacts |
| `/api/contacts/<id>` | DELETE | Delete contact |
| `/api/calls` | GET | List calls |
| `/api/messages` | GET | List messages |
| `/api/test-ai` | POST | Test AI |
| `/api/chat` | POST | Send command |
| `/incoming-call` | POST | Call webhook |
| `/incoming-sms` | POST | SMS webhook |

---

## License

MIT - 100% Free and Open Source
