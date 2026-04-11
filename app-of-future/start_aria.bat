@echo off
title ARIA AI Agent - Running
color 0B

echo.
echo ============================================================
echo          ARIA - Mohammed's Personal AI Agent
echo              Server Starting...
echo ============================================================
echo.
echo Dashboard: http://localhost:5000
echo iPhone View: http://localhost:5000/iphone
echo API Docs: http://localhost:5000/api
echo.
echo Press Ctrl+C to stop the server
echo ============================================================
echo.

cd app-of-future\flask_app

if exist "..\..\venv\Scripts\activate.bat" (
    call ..\..\venv\Scripts\activate.bat
) else if exist "venv\Scripts\activate.bat" (
    call venv\Scripts\activate.bat
)

python main.py

pause