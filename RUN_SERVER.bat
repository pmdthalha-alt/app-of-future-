@echo off
cd /d "%~dp0app-of-future"
echo Starting ARIA Server...
echo.
echo Server will run at: http://localhost:5000
echo.
echo Press Ctrl+C to stop the server
echo.
python flask_app\main.py
pause
