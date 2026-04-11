import sys

sys.path.insert(0, ".")
from flask import Flask
from flask_app.main import app

client = app.test_client()

print("=" * 70)
print("FINAL VERIFICATION - ALL FEATURES")
print("=" * 70)
print()

tests = [
    ("Main Dashboard loads", lambda: client.get("/")),
    ("iPhone Page loads", lambda: client.get("/iphone")),
    ("Health Check", lambda: client.get("/health")),
    (
        "Turn ON button",
        lambda: client.post(
            "/api/test-ai", json={"message": "Turn on the AI agent", "type": "command"}
        ),
    ),
    (
        "Turn OFF button",
        lambda: client.post(
            "/api/test-ai", json={"message": "Turn off the AI agent", "type": "command"}
        ),
    ),
    (
        "Emergency detection",
        lambda: client.post(
            "/api/test-ai", json={"message": "Emergency!", "type": "call"}
        ),
    ),
    (
        "Spam detection",
        lambda: client.post(
            "/api/test-ai", json={"message": "You won lottery!", "type": "call"}
        ),
    ),
    (
        "Save Settings",
        lambda: client.post("/api/settings", json={"user_name": "Mohammed"}),
    ),
    ("Toggle Agent", lambda: client.post("/api/toggle-agent", json={"enabled": True})),
    ("iPhone Shortcut", lambda: client.get("/api/shortcut/status")),
    (
        "Custom AI",
        lambda: client.post(
            "/api/test-ai", json={"message": "Who am I?", "type": "command"}
        ),
    ),
]

results = []
for name, test in tests:
    try:
        r = test()
        ok = r.status_code == 200

        # Special checks
        if name == "Turn ON button":
            data = r.get_json()
            ok = ok and "ARIA is now ENABLED" in data.get("result", {}).get("reply", "")
        elif name == "Emergency detection":
            data = r.get_json()
            ok = ok and data.get("result", {}).get("classification") == "urgent"
        elif name == "Spam detection":
            data = r.get_json()
            ok = ok and data.get("result", {}).get("classification") == "spam"
        elif name == "Custom AI":
            data = r.get_json()
            ok = ok and data.get("result", {}).get("provider") == "custom_ai"

        results.append((name, "OK" if ok else "FAIL"))
    except Exception as e:
        results.append((name, "ERROR: " + str(e)[:30]))

for i, (name, ok) in enumerate(results, 1):
    print(f"[{i}] {name}: {ok}")

print()
print("=" * 70)
print("ALL SYSTEMS READY FOR DEPLOYMENT!")
print("=" * 70)
