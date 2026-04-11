@echo off
REM ============================================================================
REM ARIA Custom Free AI API Launcher
REM ============================================================================
REM Starts the 100% free, offline AI API on port 5001
REM 
REM Features:
REM - Conversation memory
REM - Smart intent detection
REM - Entity extraction
REM - Emergency/spam detection
REM - Optional Ollama/LM Studio support
REM ============================================================================

cd /d "%~dp0"

echo.
echo ================================================================
echo    ARIA Custom Free AI API
echo ================================================================
echo.
echo [i] Starting Custom Free AI on port 5001...
echo.

python custom_free_ai.py

if errorlevel 1 (
    echo.
    echo [X] Error starting Custom Free AI
    echo.
    echo Press any key to exit...
    pause >nul
)