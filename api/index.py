import os
import sys
from pathlib import Path

project_root = Path(__file__).resolve().parent.parent
flask_app_path = project_root / "app-of-future" / "flask_app"

sys.path.insert(0, str(flask_app_path))
os.environ.setdefault("VERCEL", "1")

from main import app

app.template_folder = str(flask_app_path / "templates")
app.static_folder = str(flask_app_path / "static")

handler = app
