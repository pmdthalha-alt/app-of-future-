@echo off
echo 🚀 Starting ARIA Node.js Server...
echo ============================================

cd /d "%~dp0"

echo Checking Node.js installation...
node --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ❌ Node.js is not installed or not in PATH
    echo Please install Node.js from: https://nodejs.org/
    pause
    exit /b 1
)

echo ✓ Node.js found

echo Checking package.json...
if not exist package.json (
    echo ❌ package.json not found
    echo Please ensure you are in the correct directory
    pause
    exit /b 1
)

echo ✓ package.json found

echo Installing dependencies...
npm install

if %errorlevel% neq 0 (
    echo ❌ Failed to install dependencies
    pause
    exit /b 1
)

echo ✓ Dependencies installed

echo Starting ARIA server...
echo.
echo 📱 ARIA Server starting on http://localhost:3000
echo 🤖 AI Provider: %AI_PROVIDER%
echo.
echo Press Ctrl+C to stop the server
echo ============================================
echo.

node server.js

pause