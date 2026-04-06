@echo off
echo ========================================
echo ARIA - AI Phone Agent Setup
echo ========================================
echo.

REM Create virtual environment
echo [1/5] Creating virtual environment...
python -m venv venv
if errorlevel 1 (
    echo ERROR: Failed to create virtual environment
    pause
    exit /b 1
)

REM Activate virtual environment
echo [2/5] Activating virtual environment...
call venv\Scripts\activate.bat

REM Install dependencies
echo [3/5] Installing dependencies...
pip install -r requirements.txt
if errorlevel 1 (
    echo ERROR: Failed to install dependencies
    pause
    exit /b 1
)

REM Copy .env file
echo [4/5] Setting up environment...
if not exist .env (
    copy .env.example .env
    echo NOTE: Please edit .env and add your API keys!
) else (
    echo .env already exists
)

REM Check for API keys
echo.
echo [5/5] Checking configuration...
python -c "from dotenv import load_dotenv; import os; load_dotenv(); keys = ['OPENAI_API_KEY', 'TWILIO_ACCOUNT_SID', 'TWILIO_AUTH_TOKEN', 'TWILIO_PHONE_NUMBER', 'USER_PHONE']; missing = [k for k in keys if not os.getenv(k)]; print('Missing keys: ' + ', '.join(missing) if missing else 'All required keys present!')"

echo.
echo ========================================
echo SETUP COMPLETE!
echo ========================================
echo.
echo Next steps:
echo 1. Edit .env and add your API keys
echo 2. Run: python server.py
echo 3. Configure Twilio webhook to your server URL
echo.
echo For help, see: docs/SETUP.md
echo.
pause