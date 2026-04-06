@echo off
echo 🚀 Starting ARIA as Windows Service (24/7)
echo.

REM Kill existing if running
taskkill /f /im python.exe /t >nul 2>&1

REM Start daemon in background (use NSSM or Task Scheduler for true service)
start /min cmd /c "python aria_server.py"

echo ✓ ARIA daemon started (port 5000)
echo 📊 Dashboard: http://localhost:5000
echo ⏹️ Kill: taskkill /f /im python.exe

pause
