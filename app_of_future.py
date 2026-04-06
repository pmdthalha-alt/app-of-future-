# ARIA - AI Phone Agent
# WSGI entry point for production servers

from server import app, db

# Create database tables on startup
with app.app_context():
    db.create_all()

# For gunicorn/uvicorn
app = app


# For Vercel serverless
def handler(request):
    return app(request)
