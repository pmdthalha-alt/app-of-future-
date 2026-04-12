import os
import sys
from pathlib import Path

base_path = Path(__file__).resolve().parent
project_root = base_path.parent
flask_app_path = str(project_root / "flask_app")
sys.path.insert(0, flask_app_path)

os.environ.setdefault("VERCEL", "1")

# type: ignore
from main import app

app.template_folder = str(Path(flask_app_path) / "templates")
app.static_folder = str(Path(flask_app_path) / "static")

handler = app
