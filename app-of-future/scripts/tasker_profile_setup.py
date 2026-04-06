tooks #!/usr/bin/env python3
"""
Tasker Profile Setup Script for ARIA
This script helps set up Tasker profiles for Android phone automation.
"""

import json
import os
import subprocess
import logging
from typing import Dict, List

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class TaskerProfileSetup:
    """Setup Tasker profiles for ARIA phone control"""
    
    def __init__(self, config_file: str = "phone_config.json"):
        self.config = self.load_config(config_file)
        self.profiles = self.create_profiles()
    
    def load_config(self, config_file: str) -> Dict:
        """Load configuration from JSON file"""
        try:
            with open(config_file, 'r') as f:
                return json.load(f)
        except FileNotFoundError:
            logger.error(f"Config file {config_file} not found")
            return {}
    
    def create_profiles(self) -> List[Dict]:
        """Create Tasker profile definitions"""
        return [
            {
                "name": "ARIA_Webhook_Receiver",
                "description": "Receives webhooks from ARIA system",
                "triggers": [
                    {
                        "type": "Event",
                        "category": "Net",
                        "subcategory": "HTTP GET",
                        "data": "port:5000"
                    }
                ],
                "tasks": [
                    {
                        "name": "Parse_Webhook",
                        "actions": [
                            {
                                "type": "Variable Set",
                                "variable": "%ARIA_ACTION",
                                "to": "%par1"
                            },
                            {
                                "type": "Variable Set", 
                                "variable": "%ARIA_DATA",
                                "to": "%par2"
                            },
                            {
                                "type": "If",
                                "condition": "%ARIA_ACTION ~ send_text"
                            },
                            {
                                "type": "SMS Send",
                                "to": "%ARIA_PHONE_NUMBER",
                                "message": "%ARIA_MESSAGE"
                            },
                            {
                                "type": "End If"
                            }
                        ]
                    }
                ]
            },
            {
                "name": "ARIA_Message_Filter",
                "description": "Filters incoming messages for ARIA",
                "triggers": [
                    {
                        "type": "Event",
                        "category": "Phone",
                        "subcategory": "Received Text",
                        "data": "from:trusted_contacts"
                    }
                ],
                "tasks": [
                    {
                        "name": "Process_Message",
                        "actions": [
                            {
                                "type": "HTTP Post",
                                "server": "localhost:5000",
                                "path": "/webhook",
                                "data": {
                                    "action": "incoming_message",
                                    "sender": "%SMSRF",
                                    "message": "%SMSRB"
                                }
                            }
                        ]
                    }
                ]
            },
            {
                "name": "ARIA_Call_Handler",
                "description": "Handles incoming calls for ARIA",
                "triggers": [
                    {
                        "type": "Event",
                        "category": "Phone",
                        "subcategory": "Incoming Call"
                    }
                ],
                "tasks": [
                    {
                        "name": "Check_Call_Filter",
                        "actions": [
                            {
                                "type": "If",
                                "condition": "%CNUM ~ trusted_numbers"
                            },
                            {
                                "type": "Variable Set",
                                "variable": "%ARIA_CALL_ACTION",
                                "to": "answer"
                            },
                            {
                                "type": "Else"
                            },
                            {
                                "type": "Variable Set", 
                                "variable": "%ARIA_CALL_ACTION",
                                "to": "reject"
                            },
                            {
                                "type": "End If"
                            }
                        ]
                    }
                ]
            }
        ]
    
    def generate_tasker_xml(self) -> str:
        """Generate Tasker XML profile"""
        xml_template = '''<?xml version='1.0' encoding='UTF-8'?>
<TaskerData sr="" dvi="1" tv="5.11.16">
    <Profile sr="prof0" ve="true">
        <cdate>{timestamp}</cdate>
        <edate>{timestamp}</edate>
        <flags>8</flags>
        <id>0</id>
        <mid0>1</mid0>
        <nme>ARIA_Control</nme>
        <Event sr="con0" ve="true">
            <code>30</code>
            <str>[A-Z0-9]+</str>
        </Event>
    </Profile>
    <Task sr="task1">
        <cdate>{timestamp}</cdate>
        <edate>{timestamp}</edate>
        <id>1</id>
        <nme>Handle_ARIA_Webhook</nme>
        <Action sr="act0" ve="true">
            <code>548</code>
            <Bundle sr="arg0">
                <Vals sr="val">
                    <com.twofortyfouram.locale.intent.extra.BLURB>
                        <String android:type="java.lang.String" android:value="Handle ARIA webhook"/>
                    </com.twofortyfouram.locale.intent.extra.BLURB>
                </Vals>
            </Bundle>
        </Action>
    </Task>
</TaskerData>'''
        
        import time
        timestamp = str(int(time.time()))
        return xml_template.format(timestamp=timestamp)
    
    def save_tasker_profile(self, filename: str = "ARIA_Tasker_Profile.xml"):
        """Save Tasker profile to XML file"""
        xml_content = self.generate_tasker_xml()
        
        try:
            with open(filename, 'w') as f:
                f.write(xml_content)
            logger.info(f"Tasker profile saved to {filename}")
            return True
        except Exception as e:
            logger.error(f"Failed to save Tasker profile: {e}")
            return False
    
    def create_tasker_actions(self) -> Dict:
        """Create Tasker action definitions"""
        return {
            "send_text": {
                "description": "Send SMS via Tasker",
                "tasker_code": 201,
                "parameters": {
                    "to": "%ARIA_PHONE_NUMBER",
                    "message": "%ARIA_MESSAGE"
                }
            },
            "make_call": {
                "description": "Make phone call via Tasker",
                "tasker_code": 202,
                "parameters": {
                    "number": "%ARIA_PHONE_NUMBER"
                }
            },
            "set_volume": {
                "description": "Set phone volume via Tasker",
                "tasker_code": 203,
                "parameters": {
                    "volume_level": "%ARIA_VOLUME_LEVEL",
                    "volume_type": "%ARIA_VOLUME_TYPE"
                }
            },
            "toggle_wifi": {
                "description": "Toggle WiFi via Tasker",
                "tasker_code": 204,
                "parameters": {
                    "enable": "%ARIA_WIFI_ENABLE"
                }
            },
            "take_screenshot": {
                "description": "Take screenshot via Tasker",
                "tasker_code": 205,
                "parameters": {}
            }
        }
    
    def generate_tasker_import_instructions(self) -> str:
        """Generate instructions for importing Tasker profile"""
        instructions = """
# ARIA Tasker Profile Import Instructions

## Prerequisites
1. Install Tasker on your Android phone
2. Enable "Allow external access" in Tasker settings
3. Install "HTTP Request" plugin if not already installed

## Import Steps
1. Open Tasker app
2. Go to Profiles tab
3. Tap the + button to create new profile
4. Select "Event" → "Net" → "HTTP GET"
5. Set port to 5000
6. Create task and add actions from the generated XML

## Manual Setup
If automatic import fails, manually create these profiles:

### Profile 1: ARIA Webhook Receiver
- **Event**: Net → HTTP GET (port 5000)
- **Task**: Parse webhook data and execute actions

### Profile 2: Message Filter  
- **Event**: Phone → Received Text
- **Task**: Filter messages and forward to ARIA

### Profile 3: Call Handler
- **Event**: Phone → Incoming Call
- **Task**: Handle calls based on ARIA rules

## Testing
1. Send HTTP GET request to http://your-phone-ip:5000/test
2. Check Tasker logs for successful execution
3. Verify ARIA system receives webhook responses
"""
        return instructions
    
    def save_instructions(self, filename: str = "TASKER_SETUP.md"):
        """Save setup instructions to file"""
        instructions = self.generate_tasker_import_instructions()
        
        try:
            with open(filename, 'w') as f:
                f.write(instructions)
            logger.info(f"Tasker setup instructions saved to {filename}")
            return True
        except Exception as e:
            logger.error(f"Failed to save instructions: {e}")
            return False

def main():
    """Main function for Tasker profile setup"""
    setup = TaskerProfileSetup()
    
    print("ARIA Tasker Profile Setup")
    print("========================")
    
    # Save Tasker profile
    if setup.save_tasker_profile():
        print("✓ Tasker profile XML generated")
    
    # Save setup instructions
    if setup.save_instructions():
        print("✓ Tasker setup instructions generated")
    
    print("\nNext steps:")
    print("1. Import the generated XML file into Tasker")
    print("2. Follow the setup instructions in TASKER_SETUP.md")
    print("3. Test the webhook connection")
    print("4. Configure trusted contacts and blocked numbers")

if __name__ == "__main__":
    main()