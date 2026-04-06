#!/usr/bin/env python3
"""
ARIA Tunnel Helper - Exposes local server to internet for Twilio webhooks
"""

import os
import sys


def install_ngrok():
    print("Installing pyngrok...")
    os.system("pip install pyngrok")


def run_ngrok(port=5000):
    try:
        from pyngrok import ngrok
    except ImportError:
        install_ngrok()
        from pyngrok import ngrok

    print(f"Starting tunnel on port {port}...")
    tunnel = ngrok.connect(port, "http")
    print(f"\n✅ PUBLIC URL: {tunnel.public_url}")
    print("\nUse this URL in Twilio webhook configuration!")
    print("Press Ctrl+C to stop tunnel\n")

    try:
        input("Press Enter to stop tunnel...")
    except KeyboardInterrupt:
        pass
    finally:
        ngrok.kill()
        print("Tunnel stopped.")


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 5000
    run_ngrok(port)
