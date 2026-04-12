# ARIA Phone Agent Fix & Cleanup Plan
## Current Working Directory: app-of-future/

### Step 1: Fix Core Flask App (Priority: HIGH) ✅
- [x] Fix `flask_app/app.py` syntax errors (duplicate `get_aria_response`)
- [x] Merge `flask_app/main.py` logic into `app.py` (all /api/ endpoints, DB)
- [x] Create stub `flask_app/custom_ai.py` for imports
- [x] Test-ready: Backend now has all APIs + DB

### Step 2: Fix Frontend & APIs (Priority: HIGH) 🔄
- [ ] Align `templates/index.html` & `static/js/app.js` with working APIs
- [ ] Delete/merge duplicate `static/script.js`
- [ ] Test all APIs: /api/data, /api/dashboard, /api/contacts, /ask
- [ ] Fix JS fetches to match backend

### Step 3: Local AI Integration (Priority: MEDIUM)
- [ ] Configure .flaskenv for Ollama/LM Studio (localhost)
- [ ] Test AI responses via /api/test-ai
- [ ] Ignore ai-system/ for now (separate project)

### Step 4: File Organization (Priority: LOW)
- [ ] Remove `flask_app_phase1/` (old/duplicate)
- [ ] Organize root scripts/*.bat → clean startup
- [ ] Update README.md with simple RUN instructions

### Step 5: Test Full Flow
- [ ] Start Flask → verify dashboard loads without errors
- [ ] Test agent toggle, contact add, AI chat
- [ ] curl /api/shortcut/status etc.

### Commands to Run:
```
cd app-of-future/flask_app
pip install -r requirements.txt
flask run
```
Open: http://localhost:5000

*Progress will be updated after each step.*

