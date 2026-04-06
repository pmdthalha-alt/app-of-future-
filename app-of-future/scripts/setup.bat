@echo off
REM ARIA Flask App Setup Script for Windows
REM This script automates the setup process for the ARIA project

echo 🚀 Setting up ARIA Flask Application...
echo ========================================

REM Check if Python is installed
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ❌ Python is not installed or not in PATH. Please install Python first.
    pause
    exit /b 1
)

for /f "tokens=*" %%i in ('python --version') do set PYTHON_VERSION=%%i
echo ✅ Python found: %PYTHON_VERSION%

REM Check if pip is installed
pip --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ❌ pip is not installed or not in PATH. Please install pip first.
    pause
    exit /b 1
)

echo ✅ pip found

REM Navigate to the Flask app directory
cd "%~dp0.."
cd flask_app

echo 📁 Working directory: %cd%

REM Create virtual environment if it doesn't exist
if not exist "venv" (
    echo 📦 Creating virtual environment...
    python -m venv venv
    echo ✅ Virtual environment created
) else (
    echo ✅ Virtual environment already exists
)

REM Activate virtual environment
echo 🔧 Activating virtual environment...
call venv\Scripts\activate

REM Upgrade pip
echo ⬆️  Upgrading pip...
python -m pip install --upgrade pip

REM Install requirements
echo 📦 Installing Python requirements...
if exist "requirements.txt" (
    pip install -r requirements.txt
    echo ✅ Python requirements installed
) else (
    echo ❌ requirements.txt not found
    pause
    exit /b 1
)

REM Check if Node.js is installed
node --version >nul 2>&1
if %errorlevel% equ 0 (
    for /f "tokens=*" %%i in ('node --version') do set NODE_VERSION=%%i
    echo ✅ Node.js found: %NODE_VERSION%
    
    REM Install Node.js dependencies if package.json exists
    if exist "package.json" (
        echo 📦 Installing Node.js dependencies...
        npm install
        echo ✅ Node.js dependencies installed
    )
) else (
    echo ⚠️  Node.js not found. Skipping Node.js setup.
)

REM Create environment file if it doesn't exist
if not exist ".env" (
    echo 📝 Creating .env file from template...
    if exist ".env.example" (
        copy .env.example .env >nul
        echo ✅ .env file created from template
    ) else (
        echo 📝 Creating basic .env file...
        (
            echo # Flask Environment Configuration
            echo FLASK_APP=app.py
            echo FLASK_ENV=development
            echo FLASK_DEBUG=True
            echo.
            echo # Application Configuration
            echo SECRET_KEY=your_secret_key_here_change_in_production
            echo.
            echo # Database Configuration (if using SQLite)
            echo DATABASE_URL=sqlite:///app.db
            echo.
            echo # API Keys (replace with your actual keys)
            echo OPENAI_API_KEY=your_openai_api_key_here
            echo TWILIO_ACCOUNT_SID=your_twilio_account_sid_here
            echo TWILIO_AUTH_TOKEN=your_twilio_auth_token_here
            echo ELEVENLABS_API_KEY=your_elevenlabs_api_key_here
        ) > .env
        echo ✅ Basic .env file created
    )
) else (
    echo ✅ .env file already exists
)

REM Create logs directory
if not exist "logs" (
    mkdir logs
)
echo 📁 Logs directory created

echo.
echo 🎉 Setup Complete!
echo ==================
echo.
echo 📋 Next Steps:
echo 1. Edit the .env file with your API keys
 echo 2. Run the application from the flask_app folder:
echo    - Flask: python main.py
echo    - Node.js: npm start (if available)
echo.
echo 🌐 Access the application at:
echo    - Flask: http://localhost:5000
echo    - Node.js: http://localhost:3000 (if available)
echo.
echo 🔧 To activate virtual environment in the future:
echo    venv\Scripts\activate
echo.
echo 💡 To deactivate virtual environment:
echo    deactivate
echo.
echo ✨ Happy coding with ARIA! ✨
echo.
pause