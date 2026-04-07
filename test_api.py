import sys
import time
import threading
import json
import urllib.request
import urllib.error
import os

os.chdir("app-of-future")

from flask_app.main import app


def run_server():
    app.run(host="127.0.0.1", port=5555, debug=False, use_reloader=False)


server_thread = threading.Thread(target=run_server, daemon=True)
server_thread.start()

time.sleep(3)

print("Testing ARIA API on port 5555...")

tests_passed = 0
tests_failed = 0


def test_endpoint(name, url, expected_keys=None):
    global tests_passed, tests_failed
    try:
        req = urllib.request.Request(f"http://127.0.0.1:5555{url}")
        with urllib.request.urlopen(req, timeout=5) as response:
            data = json.loads(response.read().decode())
            if expected_keys:
                for key in expected_keys:
                    if key not in data:
                        print(f"  FAIL {name}: missing key '{key}'")
                        tests_failed += 1
                        return
            print(f"  PASS {name}")
            tests_passed += 1
    except Exception as e:
        print(f"  FAIL {name}: {e}")
        tests_failed += 1


test_endpoint("Health", "/health", ["status"])
test_endpoint("Status", "/api/status", ["status", "agent_enabled", "stats"])
test_endpoint("Dashboard", "/api/dashboard", ["status", "settings", "stats"])
test_endpoint("Contacts", "/api/contacts", [])
test_endpoint("Calls", "/api/calls", [])
test_endpoint("Messages", "/api/messages", [])

print("\n" + "=" * 50)
print(f"Results: {tests_passed} passed, {tests_failed} failed")
print("=" * 50)

sys.exit(0 if tests_failed == 0 else 1)
