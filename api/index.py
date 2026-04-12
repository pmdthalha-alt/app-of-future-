import os
import sys

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FLASK_APP_PATH = os.path.join(
    PROJECT_ROOT, "app-of-future", "app-of-future", "flask_app"
)
sys.path.insert(0, FLASK_APP_PATH)

from main import app

app.template_folder = os.path.join(FLASK_APP_PATH, "templates")
app.static_folder = os.path.join(FLASK_APP_PATH, "static")


def handler(request):
    return app
