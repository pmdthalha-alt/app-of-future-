import os
import sys

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(CURRENT_DIR)
FLASK_APP_PATH = os.path.join(PROJECT_ROOT, "app-of-future", "flask_app")

sys.path.insert(0, FLASK_APP_PATH)

from main import app as application

if __name__ == "__main__":
    application.run(host="0.0.0.0", port=5000)
