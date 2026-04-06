#!/usr/bin/env python3
"""
ARIA Phone Webhook Server
This script provides a webhook server for receiving phone automation responses.
Integrates with Tasker (Android) and Shortcuts (iOS) for complete phone control feedback.
"""

import json
import logging
import time
from datetime import datetime
from typing import Dict, List, Optional
from flask import Flask, request, jsonify

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

app = Flask(__name__)

class PhoneWebhookServer:
    """Webhook server for receiving phone automation responses"""
    
    def __init__(self, port: int = 5001):
        self.port = port
        self.responses = []
        self.phone_status = {
            "last_update": None,
            "battery_level": None,
            "wifi_status": None,
            "bluetooth_status": None,
            "volume_level": None,
            "brightness_level": None
        }
    
    def log_response(self, response_data: Dict):
        """Log incoming webhook responses"""
        timestamp = datetime.now().isoformat()
        log_entry = {
            "timestamp": timestamp,
            "data": response_data
        }
        
        self.responses.append(log_entry)
        
        # Keep only last 100 responses
        if len(self.responses) > 100:
            self.responses.pop(0)
        
        logger.info(f"Received webhook: {response_data}")
    
    def update_phone_status(self, status_data: Dict):
        """Update phone status from webhook data"""
        self.phone_status.update(status_data)
        self.phone_status["last_update"] = datetime.now().isoformat()
        
        logger.info(f"Updated phone status: {status_data}")
    
    @app.route('/webhook', methods=['POST'])
    def webhook_receiver(self):
        """Receive webhook from phone automation"""
        try:
            data = request.get_json()
            
            if not data:
                return jsonify({"error": "No data received"}), 400
            
            # Log the response
            self.log_response(data)
            
            # Handle different response types
            action = data.get('action', '')
            
            if action == 'phone_status':
                self.update_phone_status(data.get('status', {}))
            elif action == 'message_sent':
                logger.info(f"Message sent successfully: {data.get('message_id')}")
            elif action == 'call_made':
                logger.info(f"Call made successfully: {data.get('call_id')}")
            elif action == 'screenshot_taken':
                logger.info(f"Screenshot taken: {data.get('screenshot_path')}")
            elif action == 'error':
                logger.error(f"Phone automation error: {data.get('error_message')}")
            
            # Return success response
            return jsonify({
                "status": "received",
                "timestamp": datetime.now().isoformat(),
                "action": action
            })
            
        except Exception as e:
            logger.error(f"Error processing webhook: {e}")
            return jsonify({"error": str(e)}), 500
    
    @app.route('/status', methods=['GET'])
    def get_status(self):
        """Get current phone status"""
        return jsonify({
            "phone_status": self.phone_status,
            "response_count": len(self.responses),
            "last_response": self.responses[-1] if self.responses else None
        })
    
    @app.route('/responses', methods=['GET'])
    def get_responses(self):
        """Get all webhook responses"""
        return jsonify({
            "responses": self.responses,
            "count": len(self.responses)
        })
    
    @app.route('/clear', methods=['POST'])
    def clear_responses(self):
        """Clear all webhook responses"""
        self.responses.clear()
        logger.info("Cleared all webhook responses")
        
        return jsonify({
            "status": "cleared",
            "count": 0
        })
    
    @app.route('/test', methods=['GET'])
    def test_connection(self):
        """Test webhook connection"""
        return jsonify({
            "status": "active",
            "timestamp": datetime.now().isoformat(),
            "message": "ARIA Phone Webhook Server is running"
        })
    
    def run(self):
        """Start the webhook server"""
        logger.info(f"Starting ARIA Phone Webhook Server on port {self.port}")
        
        try:
            app.run(
                host='0.0.0.0',
                port=self.port,
                debug=False,
                use_reloader=False
            )
        except KeyboardInterrupt:
            logger.info("Webhook server stopped")

def main():
    """Main function for webhook server"""
    import argparse
    
    parser = argparse.ArgumentParser(description='ARIA Phone Webhook Server')
    parser.add_argument('--port', type=int, default=5001, help='Port to run server on')
    args = parser.parse_args()
    
    server = PhoneWebhookServer(port=args.port)
    
    print("ARIA Phone Webhook Server")
    print("=========================")
    print(f"Server running on port {args.port}")
    print("Available endpoints:")
    print(f"  POST /webhook - Receive phone automation responses")
    print(f"  GET  /status   - Get current phone status")
    print(f"  GET  /responses - Get all webhook responses")
    print(f"  POST /clear    - Clear all responses")
    print(f"  GET  /test     - Test connection")
    print("\nPress Ctrl+C to stop")
    
    server.run()

if __name__ == "__main__":
    main()