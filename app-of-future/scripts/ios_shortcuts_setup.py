#!/usr/bin/env python3
"""
iOS Shortcuts Setup Script for ARIA
This script helps set up iOS Shortcuts for iPhone automation.
"""

import json
import os
import logging
from typing import Dict, List

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class IOSShortcutsSetup:
    """Setup iOS Shortcuts for ARIA phone control"""
    
    def __init__(self, config_file: str = "phone_config.json"):
        self.config = self.load_config(config_file)
        self.shortcuts = self.create_shortcuts()
    
    def load_config(self, config_file: str) -> Dict:
        """Load configuration from JSON file"""
        try:
            with open(config_file, 'r') as f:
                return json.load(f)
        except FileNotFoundError:
            logger.error(f"Config file {config_file} not found")
            return {}
    
    def create_shortcuts(self) -> List[Dict]:
        """Create iOS Shortcut definitions"""
        return [
            {
                "name": "ARIA Webhook Receiver",
                "description": "Receives webhooks from ARIA system",
                "actions": [
                    {
                        "type": "Get Contents of URL",
                        "url": "http://localhost:5000/webhook",
                        "method": "GET"
                    },
                    {
                        "type": "Get Dictionary Value",
                        "key": "action"
                    },
                    {
                        "type": "If",
                        "condition": "action == send_text"
                    },
                    {
                        "type": "Send Message",
                        "to": "phone_number",
                        "message": "message_text"
                    },
                    {
                        "type": "End If"
                    }
                ]
            },
            {
                "name": "ARIA Message Filter",
                "description": "Filters incoming messages for ARIA",
                "triggers": [
                    {
                        "type": "Message Received",
                        "from": "trusted_contacts"
                    }
                ],
                "actions": [
                    {
                        "type": "Get Dictionary Value",
                        "key": "sender"
                    },
                    {
                        "type": "Get Dictionary Value",
                        "key": "message"
                    },
                    {
                        "type": "Get Contents of URL",
                        "url": "http://localhost:5000/webhook",
                        "method": "POST",
                        "data": {
                            "action": "incoming_message",
                            "sender": "sender",
                            "message": "message"
                        }
                    }
                ]
            },
            {
                "name": "ARIA Call Handler",
                "description": "Handles incoming calls for ARIA",
                "triggers": [
                    {
                        "type": "Incoming Call"
                    }
                ],
                "actions": [
                    {
                        "type": "Get Dictionary Value",
                        "key": "caller_number"
                    },
                    {
                        "type": "If",
                        "condition": "caller_number in trusted_numbers"
                    },
                    {
                        "type": "Set Variable",
                        "name": "call_action",
                        "value": "answer"
                    },
                    {
                        "type": "Else"
                    },
                    {
                        "type": "Set Variable",
                        "name": "call_action",
                        "value": "reject"
                    },
                    {
                        "type": "End If"
                    }
                ]
            }
        ]
    
    def generate_shortcut_json(self, shortcut_name: str) -> Dict:
        """Generate iOS Shortcut JSON format"""
        base_shortcut = {
            "WFWorkflowClientVersion": "900",
            "WFWorkflowClientRelease": "1.0",
            "WFWorkflowActions": [],
            "WFWorkflowInputContentItemClasses": [
                "WFAppStoreAppContentItem",
                "WFArticleContentItem",
                "WFContactContentItem",
                "WFFolderContentItem",
                "WFGenericFileContentItem",
                "WFImageContentItem",
                "WFiTunesProductContentItem",
                "WFLocationContentItem",
                "WFDCPosterContentItem",
                "WFPINContentItem",
                "WFPhoneNumberContentItem",
                "WFRichTextContentItem",
                "WFSafariWebPageContentItem",
                "WFStringContentItem",
                "WFURLContentItem"
            ],
            "WFWorkflowIcon": {
                "WFWorkflowIconGlyphNumber": 59622,
                "WFWorkflowIconStartColor": 4280833024
            },
            "WFWorkflowImportQuestions": [],
            "WFWorkflowTypes": [
                "NCWidget",
                "WatchKit"
            ],
            "WFWorkflowHasOutputFallback": False,
            "WFWorkflowOutputContentItemClasses": [
                "WFStringContentItem"
            ],
            "WFWorkflowSiriIntent": "SiriInShortcutsIntent",
            "WFWorkflowMinimumClientVersion": "7.0",
            "WFWorkflowInputItemAnnotations": {}
        }
        
        if shortcut_name == "ARIA Webhook Receiver":
            base_shortcut["WFWorkflowActions"] = [
                {
                    "WFWorkflowActionIdentifier": "is.workflow.actions.geturl",
                    "WFWorkflowActionParameters": {
                        "WFURL": "http://localhost:5000/webhook",
                        "WFMethod": "GET"
                    }
                },
                {
                    "WFWorkflowActionIdentifier": "is.workflow.actions.getdictionaryvalue",
                    "WFWorkflowActionParameters": {
                        "WFInput": "action"
                    }
                }
            ]
        
        return base_shortcut
    
    def save_shortcut(self, shortcut_name: str, filename: str = None):
        """Save iOS Shortcut to JSON file"""
        if filename is None:
            filename = f"ARIA_{shortcut_name.replace(' ', '_')}.shortcut"
        
        shortcut_data = self.generate_shortcut_json(shortcut_name)
        
        try:
            with open(filename, 'w') as f:
                json.dump(shortcut_data, f, indent=2)
            logger.info(f"iOS Shortcut saved to {filename}")
            return True
        except Exception as e:
            logger.error(f"Failed to save iOS Shortcut: {e}")
            return False
    
    def create_shortcut_actions(self) -> Dict:
        """Create iOS Shortcut action definitions"""
        return {
            "send_text": {
                "description": "Send message via iOS Shortcuts",
                "action_id": "is.workflow.actions.sendmessage",
                "parameters": {
                    "WFRecipients": "phone_number",
                    "WFMessage": "message_text"
                }
            },
            "make_call": {
                "description": "Make phone call via iOS Shortcuts",
                "action_id": "is.workflow.actions.phone.call",
                "parameters": {
                    "WFPhoneNumber": "phone_number"
                }
            },
            "set_volume": {
                "description": "Set phone volume via iOS Shortcuts",
                "action_id": "is.workflow.actions.setvolume",
                "parameters": {
                    "WFVolume": "volume_level"
                }
            },
            "toggle_wifi": {
                "description": "Toggle WiFi via iOS Shortcuts",
                "action_id": "is.workflow.actions.wifi",
                "parameters": {
                    "WFEnable": "enable"
                }
            },
            "take_screenshot": {
                "description": "Take screenshot via iOS Shortcuts",
                "action_id": "is.workflow.actions.screenshot",
                "parameters": {}
            }
        }
    
    def generate_shortcuts_import_instructions(self) -> str:
        """Generate instructions for importing iOS Shortcuts"""
        instructions = """
# ARIA iOS Shortcuts Import Instructions

## Prerequisites
1. Install Shortcuts app on your iPhone (iOS 12+)
2. Enable "Allow Untrusted Shortcuts" in Settings → Shortcuts
3. Ensure your iPhone and computer are on the same WiFi network

## Import Steps
1. Open Shortcuts app on iPhone
2. Tap the "+" button to create new shortcut
3. Add actions from the generated JSON files
4. Or manually create shortcuts using the templates below

## Manual Setup
If automatic import fails, manually create these shortcuts:

### Shortcut 1: ARIA Webhook Receiver
**Actions:**
1. Get Contents of URL
   - URL: http://localhost:5000/webhook
   - Method: GET
2. Get Dictionary Value
   - Key: action
3. If (action == send_text)
4. Send Message
   - To: phone_number
   - Message: message_text
5. End If

### Shortcut 2: Message Filter
**Triggers:** Message Received from trusted contacts
**Actions:**
1. Get Dictionary Value (sender)
2. Get Dictionary Value (message)
3. Get Contents of URL
   - URL: http://localhost:5000/webhook
   - Method: POST
   - Data: {"action": "incoming_message", "sender": sender, "message": message}

### Shortcut 3: Call Handler
**Triggers:** Incoming Call
**Actions:**
1. Get Dictionary Value (caller_number)
2. If (caller_number in trusted_numbers)
3. Set Variable (call_action = answer)
4. Else
5. Set Variable (call_action = reject)
6. End If

## Testing
1. Run shortcuts manually to test functionality
2. Check Shortcuts app logs for errors
3. Verify ARIA system receives webhook responses
4. Test with actual messages and calls

## Automation Setup
1. Go to Automation tab in Shortcuts app
2. Create Personal Automations
3. Set triggers for messages, calls, etc.
4. Link to corresponding shortcuts

## Siri Integration
1. Long-press shortcut to add to Siri
2. Record custom voice commands
3. Use phrases like "Hey Siri, run ARIA message filter"
"""
        return instructions
    
    def save_instructions(self, filename: str = "IOS_SHORTCUTS_SETUP.md"):
        """Save setup instructions to file"""
        instructions = self.generate_shortcuts_import_instructions()
        
        try:
            with open(filename, 'w') as f:
                f.write(instructions)
            logger.info(f"iOS Shortcuts setup instructions saved to {filename}")
            return True
        except Exception as e:
            logger.error(f"Failed to save instructions: {e}")
            return False

def main():
    """Main function for iOS Shortcuts setup"""
    setup = IOSShortcutsSetup()
    
    print("ARIA iOS Shortcuts Setup")
    print("=======================")
    
    # Save individual shortcuts
    shortcuts_to_create = ["ARIA Webhook Receiver", "ARIA Message Filter", "ARIA Call Handler"]
    
    for shortcut_name in shortcuts_to_create:
        if setup.save_shortcut(shortcut_name):
            print(f"✓ iOS Shortcut '{shortcut_name}' generated")
    
    # Save setup instructions
    if setup.save_instructions():
        print("✓ iOS Shortcuts setup instructions generated")
    
    print("\nNext steps:")
    print("1. Import the generated JSON files into iOS Shortcuts app")
    print("2. Follow the setup instructions in IOS_SHORTCUTS_SETUP.md")
    print("3. Test the webhook connection")
    print("4. Configure automation triggers")
    print("5. Set up Siri voice commands")

if __name__ == "__main__":
    main()