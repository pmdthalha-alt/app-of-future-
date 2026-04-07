@echo off
cd app-of-future
echo Starting ARIA server on port 5555...
python -c "
import sys
import time
import threading
import json
import urllib.request
sys.path.insert(0, '.')
exec(open('flask_app/main.py').read().replace('if __name__ == "__main__":', 'if False:'))

def run_server():
    app.run(host='127.0.0.1', port=5555, debug=False, use_reloader=False)

t = threading.Thread(target=run_server, daemon=True)
t.start()
time.sleep(3)

print('Testing ARIA API...')

try:
    r = urllib.request.urlopen('http://127.0.0.1:5555/health', timeout=5)
    print('Health:', json.loads(r.read().decode()))
except Exception as e:
    print('Health check failed:', e)

try:
    r = urllib.request.urlopen('http://127.0.0.1:5555/api/status', timeout=5)
    data = json.loads(r.read().decode())
    print('Status OK - Agent:', data.get('agent_enabled'), 'Mode:', data.get('mode'))
except Exception as e:
    print('Status check failed:', e)

try:
    r = urllib.request.urlopen('http://127.0.0.1:5555/api/contacts', timeout=5)
    print('Contacts OK:', len(json.loads(r.read().decode())), 'contacts')
except Exception as e:
    print('Contacts check failed:', e)

print('Server running at http://localhost:5555')
print('Press Ctrl+C to stop')
time.sleep(1)
"
