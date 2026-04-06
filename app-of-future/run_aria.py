#!/usr/bin/env python3
"""
ARIA Auto-Restart Service
Keeps the AI agent running 24/7 by monitoring and restarting if needed
"""

import os
import sys
import time
import subprocess
import signal
from datetime import datetime
from pathlib import Path


class AriaMonitor:
    def __init__(self):
        self.process = None
        self.restart_count = 0
        self.max_restarts = 5
        self.check_interval = 30  # seconds
        self.base_dir = Path(__file__).resolve().parent
        self.main_script = self.base_dir / "flask_app" / "main.py"

    def start(self):
        """Start the ARIA server"""
        print(f"[{datetime.now()}] Starting ARIA AI Agent...")

        # Run the Flask server
        env = os.environ.copy()
        env["FLASK_ENV"] = "production"

        self.process = subprocess.Popen(
            [sys.executable, str(self.main_script)],
            cwd=str(self.base_dir),
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )

        print(f"[{datetime.now()}] ARIA started with PID {self.process.pid}")

    def check(self):
        """Check if ARIA is still running"""
        if self.process is None:
            return False

        if self.process.poll() is not None:
            print(f"[{datetime.now()}] ARIA stopped unexpectedly!")
            return False

        return True

    def restart(self):
        """Restart ARIA if it stopped"""
        self.restart_count += 1

        if self.restart_count > self.max_restarts:
            print(
                f"[{datetime.now()}] Too many restarts ({self.restart_count}), stopping..."
            )
            return False

        print(f"[{datetime.now()}] Restarting ARIA (attempt {self.restart_count})...")

        # Wait a bit before restarting
        time.sleep(5)

        self.start()
        return True

    def stop(self):
        """Stop ARIA"""
        if self.process:
            print(f"[{datetime.now()}] Stopping ARIA...")
            self.process.terminate()
            try:
                self.process.wait(timeout=10)
            except:
                self.process.kill()

    def run(self):
        """Main monitoring loop"""
        print("=" * 50)
        print("ARIA Auto-Monitor Started")
        print("AI Agent will run 24/7")
        print("=" * 50)

        self.start()

        try:
            while True:
                time.sleep(self.check_interval)

                if not self.check():
                    if not self.restart():
                        break

        except KeyboardInterrupt:
            print("\nStopping monitor...")

        self.stop()
        print("ARIA stopped")


if __name__ == "__main__":
    monitor = AriaMonitor()
    monitor.run()
