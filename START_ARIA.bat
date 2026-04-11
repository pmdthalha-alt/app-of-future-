@echo off
echo ========================================
echo ARIA - Start Server with Public Access
echo ========================================
echo.
echo This will start your ARIA server.
echo After starting, you'll get a public URL
echo that you can access from your phone!
echo.
echo Press any key to continue...
pause >nul

cd /d "%~dp0app-of-future"

echo.
echo Starting ARIA server...
echo.
python flask_app\main.py

echo.
echo Server stopped.
pause
