import os
import sys

base_path = os.path.dirname(os.path.abspath(__file__))
flask_app_path = os.path.join(base_path, "..", "flask_app")
sys.path.insert(0, flask_app_path)

from main import app

app.template_folder = os.path.join(flask_app_path, "templates")
app.static_folder = os.path.join(flask_app_path, "static")

handler = app
