#!/bin/bash

# ARIA Node.js Server Startup Script

echo "🚀 Starting ARIA Node.js Server..."
echo "============================================"

# Check if we're in the right directory
if [ ! -f "server.js" ]; then
    echo "❌ Error: server.js not found"
    echo "Please run this script from the ARIA project directory"
    exit 1
fi

# Check Node.js installation
if ! command -v node &> /dev/null; then
    echo "❌ Node.js is not installed"
    echo "Please install Node.js from: https://nodejs.org/"
    exit 1
fi

echo "✓ Node.js found: $(node --version)"

# Check package.json
if [ ! -f "package.json" ]; then
    echo "❌ package.json not found"
    echo "Please ensure you are in the correct directory"
    exit 1
fi

echo "✓ package.json found"

# Install dependencies if needed
if [ ! -d "node_modules" ]; then
    echo "📦 Installing dependencies..."
    npm install
    
    if [ $? -ne 0 ]; then
        echo "❌ Failed to install dependencies"
        exit 1
    fi
    
    echo "✓ Dependencies installed"
else
    echo "✓ Dependencies already installed"
fi

# Check environment file
if [ ! -f ".env" ]; then
    echo "⚠️  Warning: .env file not found"
    echo "Using default configuration"
else
    echo "✓ Environment configuration loaded"
fi

echo ""
echo "📱 ARIA Server starting on http://localhost:3000"
echo "🤖 AI Provider: ${AI_PROVIDER:-anthropic}"
echo ""
echo "Press Ctrl+C to stop the server"
echo "============================================"
echo ""

# Start the server
node server.js