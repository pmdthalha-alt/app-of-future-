import os
import subprocess
import sys
import time
import requests
import socket
import shutil
from pathlib import Path

class AriaManager:
    def __init__(self):
        self.base_dir = Path(__file__).parent
        self.backend_script = self.base_dir / "aria_agent.py"
        self.port = 5000
        self.process = None
        self.last_backup_time = 0
        self.backup_interval = 86400  # 24 hours in seconds

    def check_requirements(self):
        """Verify that necessary Python packages are installed."""
        print("🔍 Checking system requirements...")
        required = ['flask', 'flask_cors', 'requests', 'python-dotenv']
        for pkg in required:
            try:
                __import__(pkg.replace('-', '_'))
            except ImportError:
                print(f"❌ Missing package: {pkg}. Installing now...")
                subprocess.check_call([sys.executable, "-m", "pip", "install", pkg])
        print("✅ All Python dependencies met.")

    def get_local_ip(self):
        """Find the local IP address for Android/Macrodroid connection."""
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.connect(("8.8.8.8", 80))
            ip = s.getsockname()[0]
            s.close()
            return ip
        except Exception:
            return "127.0.0.1"

    def perform_backup(self):
        """Create a timestamped backup of the database."""
        # Check for both possible DB names used in the project
        possible_dbs = ["aria_agent.db", "aria.db"]
        db_found = False
        
        for db_name in possible_dbs:
            db_path = self.base_dir / "data" / db_name
            if db_path.exists():
                backup_dir = self.base_dir / "backups"
                backup_dir.mkdir(exist_ok=True)
                
                timestamp = time.strftime("%Y%m%d-%H%M%S")
                backup_path = backup_dir / f"{db_name}.{timestamp}.bak"
                
                try:
                    shutil.copy2(db_path, backup_path)
                    print(f"\n📦 Database backup created: {backup_path}")
                    db_found = True
                except Exception as e:
                    print(f"\n❌ Failed to backup {db_name}: {e}")
        
        if db_found:
            self.last_backup_time = time.time()

    def start_backend(self):
        """Launch the ARIA Flask server."""
        print(f"🚀 Launching ARIA Backend ({self.backend_script})...")
        if not self.backend_script.exists():
            print(f"❌ Error: {self.backend_script} not found!")
            return False

        self.process = subprocess.Popen(
            [sys.executable, str(self.backend_script)],
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1,
            universal_newlines=True
        )
        return True

    def monitor_health(self):
        """Check if the server is responding and AI is reachable."""
        print("🏥 Monitoring system health...")
        local_ip = self.get_local_ip()
        print(f"🌐 ARIA is accessible on your network at: http://{local_ip}:{self.port}")
        print("📱 Use this IP in your MacroDroid configuration on Android!")
        
        time.sleep(5) # Give it a moment to start
        
        while True:
            # Check if it's time for a daily backup
            if time.time() - self.last_backup_time > self.backup_interval:
                self.perform_backup()

            try:
                response = requests.get(f"http://127.0.0.1:{self.port}/api/status", timeout=5)
                if response.status_code == 200:
                    status = response.json()
                    enabled = "ACTIVE" if status.get('enabled') else "STANDBY"
                    print(f"[{time.strftime('%H:%M:%S')}] ARIA Status: {enabled} | Calls Handled: {status.get('stats', {}).get('calls_handled', 0)}", end='\r')
                else:
                    print(f"\n⚠️ Warning: Server responded with code {response.status_code}")
            except Exception as e:
                print(f"\n🚨 Connection Lost! Attempting to restart backend...")
                if self.process:
                    self.process.terminate()
                self.start_backend()
            
            time.sleep(10)

    def run(self):
        print("==========================================")
        print("   ARIA MASTER CONTROLLER - STARTING UP   ")
        print("==========================================")
        
        self.check_requirements()
        
        # Create data directory if it doesn't exist
        (self.base_dir / "data").mkdir(exist_ok=True)
        
        if self.start_backend():
            try:
                self.monitor_health()
            except KeyboardInterrupt:
                print("\n\n🛑 Shutting down ARIA...")
                if self.process:
                    self.process.terminate()
                sys.exit(0)

if __name__ == "__main__":
    manager = AriaManager()
    manager.run()