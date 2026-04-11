@echo off
title ARIA AI Agent - Complete Setup
color 0A

echo.
echo ============================================================
echo          ARIA - Mohammed's Personal AI Agent
echo              Complete Setup & Installation
echo ============================================================
echo.
echo This will set up your 100% FREE AI phone agent system!
echo.
echo - FREE AI (Hugging Face)
echo - FREE phone integration (Android + Macrodroid)
echo - Professional dashboard
echo - 24/7 operation
echo - No monthly fees
echo.
pause

echo.
echo [1/5] Checking Python installation...
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python not found! Please install Python 3.8+
    echo Download from: https://python.org
    pause
    exit /b 1
)
echo ✓ Python found!

echo.
echo [2/5] Checking for virtual environment...
if not exist "venv" (
    echo Creating virtual environment...
    python -m venv venv
)
echo ✓ Virtual environment ready!

echo.
echo [3/5] Installing dependencies...
call venv\Scripts\activate.bat
pip install flask flask-cors flask-sqlalchemy python-dotenv requests 2>nul
if errorlevel 1 (
    echo WARNING: Some packages may have failed to install
)
echo ✓ Dependencies installed!

echo.
echo [4/5] Setting up configuration...
if not exist "flask_app\.env" (
    copy "flask_app\.env.example" "flask_app\.env" >nul 2>&1
    echo ✓ Configuration file created!
    echo.
    echo IMPORTANT: Edit flask_app\.env to configure:
    echo - AI settings (already set to FREE Hugging Face)
    echo - Android webhook settings
    echo - Database settings
) else (
    echo ✓ Configuration already exists!
)

echo.
echo [5/5] Creating data directories...
if not exist "data" mkdir data
if not exist "data\recordings" mkdir data\recordings
if not exist "data\logs" mkdir data\logs
echo ✓ Directories created!

echo.
echo ============================================================
echo              Setup Complete! 🎉
echo ============================================================
echo.
echo Next Steps:
echo.
echo 1. Read FREE_SOLUTION.md for Android setup
echo 2. Install Macrodroid on your Android phone
echo 3. Configure the macros as described
echo 4. Run the server with: start_aria.bat
echo.
echo Your AI agent will be available at:
echo http://localhost:5000
echo.
echo For support, check the documentation files:
echo - FREE_SOLUTION.md (Free phone setup)
echo - INTEGRATIONS_GUIDE.md (Multi-platform)
echo - HOW_TO_RUN.txt (Quick start)
echo.
pause

:: Ask if user wants to start the server now
echo.
set /p startnow="Do you want to start ARIA now? (Y/N): "
if /i "%startnow%"=="Y" (
    echo Starting ARIA...
    start start_aria.bat
) else (
    echo You can start ARIA later by running: start_aria.bat
)

echo.
echo Setup completed successfully!
pause