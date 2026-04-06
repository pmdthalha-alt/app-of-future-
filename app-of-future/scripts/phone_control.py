#!/usr/bin/env python3
"""
ARIA Phone Control Script
This script provides automation for controlling phone functions via webhooks.
Integrates with Tasker (Android) and Shortcuts (iOS) for complete phone control.
"""

import requests
import json
import time
import logging
from datetime import datetime
from typing import Dict, List, Optional

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('phone_control.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class PhoneController:
    """Main class for controlling phone functions via webhooks"""
    
    def __init__(self, config_file: str = "phone_config.json"):
        self.config = self.load_config(config_file)
        self.base_url = self.config.get('base_url', '')
        self.platform = self.config.get('platform', 'android')  # android or ios
        self.api_key = self.config.get('api_key', '')
        
        logger.info(f"Initialized PhoneController for {self.platform}")
    
    def load_config(self, config_file: str) -> Dict:
        """Load configuration from JSON file"""
        try:
            with open(config_file, 'r') as f:
                return json.load(f)
        except FileNotFoundError:
            logger.warning(f"Config file {config_file} not found, using defaults")
            return self.get_default_config()
    
    def get_default_config(self) -> Dict:
        """Return default configuration"""
        return {
            "base_url": "http://localhost:5000",
            "platform": "android",
            "api_key": "",
            "tasker_profile": {
                "enabled": True,
                "profile_name": "ARIA_Control"
            },
            "ios_shortcuts": {
                "enabled": True,
                "shortcut_name": "ARIA_Control"
            }
        }
    
    def send_webhook(self, action: str, data: Dict = None) -> bool:
        """Send webhook to phone automation system"""
        if not self.base_url:
            logger.error("No base URL configured")
            return False
        
        payload = {
            "action": action,
            "timestamp": datetime.now().isoformat(),
            "platform": self.platform
        }
        
        if data:
            payload.update(data)
        
        headers = {
            "Content-Type": "application/json"
        }
        
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        
        try:
            response = requests.post(
                f"{self.base_url}/webhook",
                json=payload,
                headers=headers,
                timeout=10
            )
            
            if response.status_code == 200:
                logger.info(f"Successfully sent {action} to {self.platform}")
                return True
            else:
                logger.error(f"Failed to send {action}: {response.status_code}")
                return False
                
        except requests.exceptions.RequestException as e:
            logger.error(f"Request failed for {action}: {e}")
            return False
    
    # Message Control Functions
    def send_text_message(self, phone_number: str, message: str) -> bool:
        """Send a text message via phone automation"""
        logger.info(f"Sending text to {phone_number}: {message[:50]}...")
        
        return self.send_webhook("send_text", {
            "phone_number": phone_number,
            "message": message
        })
    
    def read_messages(self, contact_filter: str = None) -> bool:
        """Read messages from phone"""
        logger.info("Reading messages from phone")
        
        return self.send_webhook("read_messages", {
            "contact_filter": contact_filter
        })
    
    def delete_message(self, message_id: str) -> bool:
        """Delete a specific message"""
        logger.info(f"Deleting message {message_id}")
        
        return self.send_webhook("delete_message", {
            "message_id": message_id
        })
    
    def mark_as_read(self, message_id: str) -> bool:
        """Mark message as read"""
        logger.info(f"Marking message {message_id} as read")
        
        return self.send_webhook("mark_as_read", {
            "message_id": message_id
        })
    
    # Call Control Functions
    def make_call(self, phone_number: str) -> bool:
        """Make a phone call"""
        logger.info(f"Making call to {phone_number}")
        
        return self.send_webhook("make_call", {
            "phone_number": phone_number
        })
    
    def answer_call(self) -> bool:
        """Answer incoming call"""
        logger.info("Answering incoming call")
        
        return self.send_webhook("answer_call")
    
    def end_call(self) -> bool:
        """End current call"""
        logger.info("Ending current call")
        
        return self.send_webhook("end_call")
    
    def reject_call(self) -> bool:
        """Reject incoming call"""
        logger.info("Rejecting incoming call")
        
        return self.send_webhook("reject_call")
    
    def mute_call(self) -> bool:
        """Mute current call"""
        logger.info("Muting current call")
        
        return self.send_webhook("mute_call")
    
    # App Control Functions
    def open_app(self, app_name: str) -> bool:
        """Open a specific app"""
        logger.info(f"Opening app: {app_name}")
        
        return self.send_webhook("open_app", {
            "app_name": app_name
        })
    
    def close_app(self, app_name: str) -> bool:
        """Close a specific app"""
        logger.info(f"Closing app: {app_name}")
        
        return self.send_webhook("close_app", {
            "app_name": app_name
        })
    
    def launch_browser(self, url: str = None) -> bool:
        """Launch browser with optional URL"""
        logger.info(f"Launching browser{f' with URL: {url}' if url else ''}")
        
        return self.send_webhook("launch_browser", {
            "url": url
        })
    
    # Notification Control Functions
    def get_notifications(self) -> bool:
        """Get current notifications"""
        logger.info("Getting current notifications")
        
        return self.send_webhook("get_notifications")
    
    def clear_notifications(self) -> bool:
        """Clear all notifications"""
        logger.info("Clearing all notifications")
        
        return self.send_webhook("clear_notifications")
    
    def dismiss_notification(self, notification_id: str) -> bool:
        """Dismiss specific notification"""
        logger.info(f"Dismissing notification {notification_id}")
        
        return self.send_webhook("dismiss_notification", {
            "notification_id": notification_id
        })
    
    # System Control Functions
    def set_volume(self, volume_level: int, volume_type: str = "media") -> bool:
        """Set phone volume (0-100)"""
        logger.info(f"Setting {volume_type} volume to {volume_level}%")
        
        return self.send_webhook("set_volume", {
            "volume_level": volume_level,
            "volume_type": volume_type
        })
    
    def toggle_wifi(self, enable: bool) -> bool:
        """Enable or disable WiFi"""
        logger.info(f"{'Enabling' if enable else 'Disabling'} WiFi")
        
        return self.send_webhook("toggle_wifi", {
            "enable": enable
        })
    
    def toggle_bluetooth(self, enable: bool) -> bool:
        """Enable or disable Bluetooth"""
        logger.info(f"{'Enabling' if enable else 'Disabling'} Bluetooth")
        
        return self.send_webhook("toggle_bluetooth", {
            "enable": enable
        })
    
    def set_brightness(self, brightness_level: int) -> bool:
        """Set screen brightness (0-100)"""
        logger.info(f"Setting brightness to {brightness_level}%")
        
        return self.send_webhook("set_brightness", {
            "brightness_level": brightness_level
        })
    
    def take_screenshot(self) -> bool:
        """Take screenshot on phone"""
        logger.info("Taking screenshot")
        
        return self.send_webhook("take_screenshot")
    
    def vibrate(self, duration: int = 1000) -> bool:
        """Make phone vibrate"""
        logger.info(f"Making phone vibrate for {duration}ms")
        
        return self.send_webhook("vibrate", {
            "duration": duration
        })
    
    # Location and Sensor Functions
    def get_location(self) -> bool:
        """Get current phone location"""
        logger.info("Getting phone location")
        
        return self.send_webhook("get_location")
    
    def get_battery_level(self) -> bool:
        """Get battery level"""
        logger.info("Getting battery level")
        
        return self.send_webhook("get_battery_level")
    
    def get_network_info(self) -> bool:
        """Get network information"""
        logger.info("Getting network information")
        
        return self.send_webhook("get_network_info")
    
    # Advanced Functions
    def start_screen_record(self, duration: int = 0) -> bool:
        """Start screen recording"""
        logger.info(f"Starting screen recording{f' for {duration}s' if duration > 0 else ''}")
        
        return self.send_webhook("start_screen_record", {
            "duration": duration
        })
    
    def stop_screen_record(self) -> bool:
        """Stop screen recording"""
        logger.info("Stopping screen recording")
        
        return self.send_webhook("stop_screen_record")
    
    def send_sms_auto_reply(self, message: str) -> bool:
        """Set SMS auto-reply message"""
        logger.info(f"Setting SMS auto-reply: {message}")
        
        return self.send_webhook("set_auto_reply", {
            "message": message
        })
    
    def enable_do_not_disturb(self, duration: int = 0) -> bool:
        """Enable Do Not Disturb mode"""
        logger.info(f"Enabling Do Not Disturb{f' for {duration}s' if duration > 0 else ''}")
        
        return self.send_webhook("enable_dnd", {
            "duration": duration
        })
    
    def disable_do_not_disturb(self) -> bool:
        """Disable Do Not Disturb mode"""
        logger.info("Disabling Do Not Disturb")
        
        return self.send_webhook("disable_dnd")
    
    # Utility Functions
    def test_connection(self) -> bool:
        """Test connection to phone automation"""
        logger.info("Testing connection to phone automation")
        
        return self.send_webhook("test_connection")
    
    def get_phone_status(self) -> bool:
        """Get overall phone status"""
        logger.info("Getting phone status")
        
        return self.send_webhook("get_phone_status")
    
    def execute_routine(self, routine_name: str) -> bool:
        """Execute a predefined routine"""
        logger.info(f"Executing routine: {routine_name}")
        
        return self.send_webhook("execute_routine", {
            "routine_name": routine_name
        })

def main():
    """Main function for testing phone control"""
    controller = PhoneController()
    
    print("ARIA Phone Control System")
    print("=========================")
    print("Available commands:")
    print("1. Test connection")
    print("2. Send test message")
    print("3. Make test call")
    print("4. Get phone status")
    print("5. Set volume")
    print("6. Take screenshot")
    print("7. Exit")
    
    while True:
        try:
            choice = input("\nEnter choice (1-7): ").strip()
            
            if choice == '1':
                controller.test_connection()
            elif choice == '2':
                phone = input("Enter phone number: ")
                message = input("Enter message: ")
                controller.send_text_message(phone, message)
            elif choice == '3':
                phone = input("Enter phone number: ")
                controller.make_call(phone)
            elif choice == '4':
                controller.get_phone_status()
            elif choice == '5':
                volume = int(input("Enter volume level (0-100): "))
                controller.set_volume(volume)
            elif choice == '6':
                controller.take_screenshot()
            elif choice == '7':
                print("Exiting...")
                break
            else:
                print("Invalid choice")
                
        except KeyboardInterrupt:
            print("\nExiting...")
            break
        except Exception as e:
            logger.error(f"Error in main loop: {e}")

if __name__ == "__main__":
    main()