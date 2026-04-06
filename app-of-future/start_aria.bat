@echo off
echo ========================================
echo ARIA Server Starter (with Ollama)
echo ========================================
echo.

REM Check if Ollama is running
echo Checking Ollama...
curl -s http://localhost:11434/api/tags >nul 2>&1
if %ERRORLEVEL% NEQ 0 (
    echo WARNING: Ollama is not running!
    echo Starting Ollama...
    start "" "%USERPROFILE%\AppData\Local\Programs\Ollama\ollama.exe" serve
    timeout /t 5 /nobreak >nul
)

echo.
echo Starting ARIA Flask Server...
cd /d "%~dp0"

REM Try Python or Python3
python flask_app\main.py > aria.log 2>&1
if %ERRORLEVEL% NEQ 0 (
    python3 flask_app\main.py > aria.log 2>&1
    if %ERRORLEVEL% NEQ 0 (
        echo ERROR: Python not found!
        echo Please install Python from https://python.org
        pause
        exit /b 1
    )
)

echo Server stopped.
pause
