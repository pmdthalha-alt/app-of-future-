# Flask Environment Configuration
FLASK_APP=app.py
FLASK_ENV=development
FLASK_DEBUG=True
FLASK_RUN_HOST=0.0.0.0
FLASK_RUN_PORT=5000

# Application Configuration
SECRET_KEY=your_secret_key_here

# Database Configuration (if using SQLite)
DATABASE_URL=sqlite:///app.db

# API Keys (move these to .env for production)
OPENAI_API_KEY=your_openai_api_key_here
TWILIO_ACCOUNT_SID=your_twilio_account_sid_here
TWILIO_AUTH_TOKEN=your_twilio_auth_token_here
ELEVENLABS_API_KEY=your_elevenlabs_api_key_here