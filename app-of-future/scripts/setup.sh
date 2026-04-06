#!/bin/bash

# ARIA Flask App Setup Script for Mac/Linux
# This script automates the setup process for the ARIA project

echo "🚀 Setting up ARIA Flask Application..."
echo "========================================"

# Check if Python is installed
if ! command -v python3 &> /dev/null; then
    echo "❌ Python3 is not installed. Please install Python3 first."
    exit 1
fi

echo "✅ Python3 found: $(python3 --version)"

# Check if pip is installed
if ! command -v pip3 &> /dev/null; then
    echo "❌ pip3 is not installed. Please install pip3 first."
    exit 1
fi

echo "✅ pip3 found"

# Navigate to the Flask app directory
cd "$(dirname "$0")/.."
cd flask_app

echo "📁 Working directory: $(pwd)"

# Create virtual environment if it doesn't exist
if [ ! -d "venv" ]; then
    echo "📦 Creating virtual environment..."
    python3 -m venv venv
    echo "✅ Virtual environment created"
else
    echo "✅ Virtual environment already exists"
fi

# Activate virtual environment
echo "🔧 Activating virtual environment..."
source venv/bin/activate

# Upgrade pip
echo "⬆️  Upgrading pip..."
pip install --upgrade pip

# Install requirements
echo "📦 Installing Python requirements..."
if [ -f "requirements.txt" ]; then
    pip install -r requirements.txt
    echo "✅ Python requirements installed"
else
    echo "❌ requirements.txt not found"
    exit 1
fi

# Check if Node.js is installed
if command -v node &> /dev/null; then
    echo "✅ Node.js found: $(node --version)"
    
    # Install Node.js dependencies if package.json exists
    if [ -f "package.json" ]; then
        echo "📦 Installing Node.js dependencies..."
        npm install
        echo "✅ Node.js dependencies installed"
    fi
else
    echo "⚠️  Node.js not found. Skipping Node.js setup."
fi

# Create environment file if it doesn't exist
if [ ! -f ".env" ]; then
    echo "📝 Creating .env file from template..."
    if [ -f ".env.example" ]; then
        cp .env.example .env
        echo "✅ .env file created from template"
    else
        echo "📝 Creating basic .env file..."
        cat > .env << EOF
# Flask Environment Configuration
FLASK_APP=app.py
FLASK_ENV=development
FLASK_DEBUG=True

# Application Configuration
SECRET_KEY=your_secret_key_here_change_in_production

# Database Configuration (if using SQLite)
DATABASE_URL=sqlite:///app.db

# API Keys (replace with your actual keys)
OPENAI_API_KEY=your_openai_api_key_here
TWILIO_ACCOUNT_SID=your_twilio_account_sid_here
TWILIO_AUTH_TOKEN=your_twilio_auth_token_here
ELEVENLABS_API_KEY=your_elevenlabs_api_key_here
EOF
        echo "✅ Basic .env file created"
    fi
else
    echo "✅ .env file already exists"
fi

# Create logs directory
mkdir -p logs
echo "📁 Logs directory created"

# Set proper permissions
chmod +x ../scripts/*.sh 2>/dev/null || true

echo ""
echo "🎉 Setup Complete!"
echo "=================="
echo ""
echo "📋 Next Steps:"
echo "1. Edit the .env file with your API keys"
echo "2. Run the application:"
echo "   - Flask: python app.py"
echo "   - Node.js: npm start (if available)"
echo ""
echo "🌐 Access the application at:"
echo "   - Flask: http://localhost:5000"
echo "   - Node.js: http://localhost:3000 (if available)"
echo ""
echo "🔧 To activate virtual environment in the future:"
echo "   source venv/bin/activate"
echo ""
echo "💡 To deactivate virtual environment:"
echo "   deactivate"
echo ""
echo "✨ Happy coding with ARIA! ✨"