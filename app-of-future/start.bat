@echo off
echo ========================================
echo   ARIA - AI Phone Agent (24/7)
echo ========================================
echo.

REM Check for virtual environment
if not exist venv (
    echo Creating virtual environment...
    python -m venv venv
)

REM Activate
call venv\Scripts\activate.bat

REM Install dependencies if needed
if not exist venv\.deps_installed (
    echo Installing dependencies...
    pip install -r requirements.txt
    echo. > venv\.deps_installed
)

REM Check for .env
if not exist .env (
    if exist .env.example (
        copy .env.example .env
        echo Created .env - PLEASE ADD YOUR API KEYS!
    )
)

REM Check API keys
python -c "import os; from dotenv import load_dotenv; load_dotenv(); keys=['OPENAI_API_KEY','TWILIO_ACCOUNT_SID','TWILIO_AUTH_TOKEN','TWILIO_PHONE_NUMBER','USER_PHONE']; missing=[k for k in keys if not os.getenv(k)]; print('WARNING: Missing keys: '+', '.join(missing) if missing else 'All keys OK!')"

echo.
echo Starting ARIA...
echo Dashboard: http://localhost:5000
echo.

REM Run with gunicorn for production
set FLASK_ENV=production
gunicorn --bind 0.0.0.0:5000 --workers 2 --timeout 60 server:app