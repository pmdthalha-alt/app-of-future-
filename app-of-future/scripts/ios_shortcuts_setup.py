#!/usr/bin/env python3
"""
Generate simple iPhone Shortcut templates for the current ARIA Flask app.
"""

import json
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent


SHORTCUTS = {
    "shortcuts": [
        {
            "name": "ARIA Toggle On",
            "endpoint": "/api/shortcut/toggle",
            "method": "POST",
            "json_body": {"enabled": True},
        },
        {
            "name": "ARIA Toggle Off",
            "endpoint": "/api/shortcut/toggle",
            "method": "POST",
            "json_body": {"enabled": False},
        },
        {
            "name": "Ask ARIA",
            "endpoint": "/api/shortcut/command",
            "method": "POST",
            "json_body": {"command": "${ProvidedInput}"},
        },
        {
            "name": "ARIA Summary",
            "endpoint": "/api/shortcut/status",
            "method": "GET",
        },
    ]
}


def main():
    output = BASE_DIR / "aria_shortcut.generated.json"
    output.write_text(json.dumps(SHORTCUTS, indent=2), encoding="utf-8")
    print(f"Saved shortcut template to {output}")
    print("Use scripts/ios_shortcuts.md for the full manual iPhone setup.")


if __name__ == "__main__":
    main()
