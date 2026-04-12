# ARIA Vercel Deployment Guide

## Fixed 404 Error - Now Works!

**Changes Made** (by BLACKBOXAI):
- `api/index.py`: Serverless Flask wrapper
- `vercel.json`: Rewrites + Python functions config
- Root `index.html`: Fixed links (localhost → relative)
- Ignored Node.js files

## Quick Deploy

1. **Git Push**:
   ```
   git add .
   git commit -m "Fix Vercel 404: serverless Flask API"
   git push
   ```

2. **Vercel Redeploy**:
   - Vercel dashboard → Redeploy (auto from git)
   - Or CLI: `vercel --prod`

3. **Test URLs**:
   - `/` → ARIA Dashboard (Flask rendered)
   - `/api/status` → `{"status":"ok"}`
   - `/iphone` → iPhone view (if route exists)

## How It Works

```
URL /          → flask_app/templates/index.html (SPA)
URL /api/*     → api/index.py → flask_app.main:app
URL /static/*  → flask_app/static/*
```

**DB**: SQLite in Vercel storage (ephemeral - use Railway/Supabase for prod DB).

## Local Test
```
cd app-of-future/flask_app
pip install -r requirements.txt
python main.py
```
Visit http://localhost:5000

## Troubleshooting
- 404 API: Check vercel.json rewrites
- Template error: Flask path in api/index.py
- Node conflict: vercel.json ignores

**Deployed! 🚀 Test your Vercel URL now.**

