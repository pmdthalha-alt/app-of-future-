@echo off
echo ========================================
echo ARIA Suite - Quick Setup
echo ========================================
echo.

REM Setup Python API Client
echo [1/4] Setting up Python API Client...
cd /d "%~dp0aria_client"
pip install -e . 2>nul
if errorlevel 1 (
    echo Failed to setup aria_client
) else (
    echo aria_client installed
)

REM Setup CLI
echo [2/4] Setting up CLI Tool...
cd /d "%~dp0aria_cli"
pip install -e . 2>nul
if errorlevel 1 (
    echo Failed to setup aria_cli
) else (
    echo aria_cli installed
)

echo.
echo ========================================
echo Setup Complete!
echo ========================================
echo.
echo To use the CLI:
echo   aria status
echo   aria toggle on
echo   aria list-contacts
echo.
echo To start ARIA server:
echo   cd app-of-future
echo   python flask_app\main.py
echo.
echo To run Desktop app:
echo   cd aria-desktop
echo   npm install
echo   npm run dev
echo.
echo To run Mobile app:
echo   cd aria-mobile
echo   flutter pub get
echo   flutter run
echo.
pause
