@echo off
echo ========================================
echo ARIA + Ollama Quick Start
echo ========================================
echo.

echo [1/2] Starting Ollama AI Server...
start "" "C:\Users\pmdth\AppData\Local\Programs\ollama\ollama.exe" serve
echo Ollama started...
echo.

echo [2/2] Starting ARIA Web Server...
cd /d "%~dp0app-of-future"
python flask_app\main.py

echo.
echo If you see errors above, make sure Ollama is installed.
echo Download from: https://ollama.com
echo.
pause
