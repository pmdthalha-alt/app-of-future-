import os
import sys

base_path = os.path.dirname(os.path.abspath(__file__))
flask_app_path = os.path.join(base_path, "flask_app")

sys.path.insert(0, flask_app_path)
os.environ.setdefault("VERCEL", "1")

from main import app as application

application.template_folder = os.path.join(flask_app_path, "templates")
application.static_folder = os.path.join(flask_app_path, "static")

if __name__ == "__main__":
    application.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
