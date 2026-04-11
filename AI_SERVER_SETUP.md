# ARIA + AI Server Setup

## Option 1: Ollama (Recommended - FREE)

Ollama is already installed on your computer!

### Quick Start:
1. Double-click `START_ARIA_FULL.bat`
2. That will start both Ollama and ARIA automatically

### Manual Start:
```cmd
"C:\Users\pmdth\AppData\Local\Programs\ollama\ollama.exe" serve
```

Then in another terminal:
```cmd
cd app-of-future
python flask_app/main.py
```

### Download More AI Models:
```cmd
ollama pull llama3
ollama pull mistral
ollama pull codellama
```

---

## Option 2: LM Studio (Alternative - FREE)

LM Studio is another free option that works great with ARIA.

### Download:
1. Go to https://lmstudio.ai
2. Download and install LM Studio
3. Open LM Studio
4. Download a model (try "Qwen 2.5" or "Llama 3")
5. Click "Start Server" (make sure it shows port 1234)

### In ARIA .env file:
```
LM_STUDIO_URL=http://localhost:1234/v1/chat/completions
LM_STUDIO_MODEL=qwen2.5
```

---

## What Each Server Does

| Server | Port | Purpose |
|--------|------|---------|
| ARIA Web | 5000 | Your phone agent dashboard |
| Ollama | 11434 | Local AI brain |
| LM Studio | 1234 | Local AI brain (alternative) |

---

## Troubleshooting

### "Connection refused" error?
- Make sure Ollama is running first
- Or make sure LM Studio server is started

### Want to switch AI providers?
Edit `app-of-future/.env`:
```
AI_PROVIDER=ollama    # Use Ollama
AI_PROVIDER=lmstudio # Use LM Studio
```

### Check which AI is running:
```cmd
ollama list
```

---

## No External APIs Needed!

ARIA is 100% FREE - no paid API keys needed!
- Uses Ollama or LM Studio (both FREE)
- Uses your own computer's AI power
- No monthly fees
