#!/usr/bin/env python3
"""
Complete ARIA Phone Setup Script
This script provides a comprehensive setup for the complete ARIA phone automation system.
Includes all components: control scripts, webhook server, Tasker profiles, iOS shortcuts, and configuration.
"""

import os
import sys
import json
import subprocess
import logging
from pathlib import Path

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class CompletePhoneSetup:
    """Complete setup for ARIA phone automation system"""
    
    def __init__(self):
        self.project_root = Path(__file__).parent.parent
        self.scripts_dir = self.project_root / "scripts"
        self.docs_dir = self.project_root / "docs"
        
        # Check if we're in the right directory
        if not (self.project_root / "README.md").exists():
            logger.error("Please run this script from the ARIA project root directory")
            sys.exit(1)
    
    def check_prerequisites(self) -> bool:
        """Check if all prerequisites are met"""
        print("🔍 Checking Prerequisites...")
        print("=" * 50)
        
        # Check Python version
        python_version = sys.version_info
        if python_version.major < 3 or (python_version.major == 3 and python_version.minor < 8):
            logger.error(f"Python 3.8+ required, found {python_version.major}.{python_version.minor}")
            return False
        print(f"✓ Python {python_version.major}.{python_version.minor}.{python_version.micro}")
        
        # Check if required directories exist
        required_dirs = ["scripts", "docs", "flask_app"]
        for dir_name in required_dirs:
            if not (self.project_root / dir_name).exists():
                logger.error(f"Required directory missing: {dir_name}")
                return False
            print(f"✓ Directory: {dir_name}")
        
        # Check if key files exist
        key_files = [
            "scripts/phone_control.py",
            "scripts/phone_config.json",
            "scripts/tasker_profile_setup.py",
            "scripts/ios_shortcuts_setup.py",
            "scripts/phone_webhook_server.py"
        ]
        
        for file_path in key_files:
            if not (self.project_root / file_path).exists():
                logger.error(f"Required file missing: {file_path}")
                return False
            print(f"✓ File: {file_path}")
        
        print("✅ All prerequisites met!")
        return True
    
    def setup_phone_config(self) -> bool:
        """Setup phone configuration"""
        print("\n⚙️  Setting up Phone Configuration...")
        print("=" * 50)
        
        config_file = self.scripts_dir / "phone_config.json"
        
        if not config_file.exists():
            logger.error("Phone config file not found")
            return False
        
        try:
            with open(config_file, 'r') as f:
                config = json.load(f)
            
            # Update configuration based on user input
            print("Current configuration:")
            print(f"  Platform: {config.get('platform', 'unknown')}")
            print(f"  Base URL: {config.get('base_url', 'not set')}")
            
            # Ask user for platform preference
            platform = input("\nPlatform (android/ios): ").strip().lower()
            if platform in ['android', 'ios']:
                config['platform'] = platform
                print(f"✓ Set platform to: {platform}")
            
            # Ask for base URL
            base_url = input("Base URL (default: http://localhost:3000): ").strip()
            if base_url:
                config['base_url'] = base_url
                print(f"✓ Set base URL to: {base_url}")
            
            # Update Tasker/Shortcuts settings
            if platform == 'android':
                config['tasker_profile']['enabled'] = True
                config['ios_shortcuts']['enabled'] = False
                print("✓ Enabled Tasker profile")
            elif platform == 'ios':
                config['tasker_profile']['enabled'] = False
                config['ios_shortcuts']['enabled'] = True
                print("✓ Enabled iOS Shortcuts")
            
            # Save updated configuration
            with open(config_file, 'w') as f:
                json.dump(config, f, indent=2)
            
            print("✅ Phone configuration updated!")
            return True
            
        except Exception as e:
            logger.error(f"Error updating phone config: {e}")
            return False
    
    def setup_tasker_profiles(self) -> bool:
        """Setup Tasker profiles for Android"""
        print("\n🤖 Setting up Tasker Profiles...")
        print("=" * 50)
        
        if not (self.scripts_dir / "tasker_profile_setup.py").exists():
            logger.error("Tasker setup script not found")
            return False
        
        try:
            # Run Tasker profile setup
            result = subprocess.run([
                sys.executable, 
                str(self.scripts_dir / "tasker_profile_setup.py")
            ], capture_output=True, text=True)
            
            if result.returncode == 0:
                print("✅ Tasker profiles generated successfully!")
                print("📁 Generated files:")
                print("  - ARIA_Tasker_Profile.xml")
                print("  - TASKER_SETUP.md")
                return True
            else:
                logger.error(f"Tasker setup failed: {result.stderr}")
                return False
                
        except Exception as e:
            logger.error(f"Error running Tasker setup: {e}")
            return False
    
    def setup_ios_shortcuts(self) -> bool:
        """Setup iOS Shortcuts for iPhone"""
        print("\n🍎 Setting up iOS Shortcuts...")
        print("=" * 50)
        
        if not (self.scripts_dir / "ios_shortcuts_setup.py").exists():
            logger.error("iOS shortcuts setup script not found")
            return False
        
        try:
            # Run iOS shortcuts setup
            result = subprocess.run([
                sys.executable, 
                str(self.scripts_dir / "ios_shortcuts_setup.py")
            ], capture_output=True, text=True)
            
            if result.returncode == 0:
                print("✅ iOS Shortcuts generated successfully!")
                print("📁 Generated files:")
                print("  - ARIA_*.shortcut files")
                print("  - IOS_SHORTCUTS_SETUP.md")
                return True
            else:
                logger.error(f"iOS shortcuts setup failed: {result.stderr}")
                return False
                
        except Exception as e:
            logger.error(f"Error running iOS shortcuts setup: {e}")
            return False
    
    def setup_webhook_server(self) -> bool:
        """Setup webhook server for phone responses"""
        print("\n🌐 Setting up Webhook Server...")
        print("=" * 50)
        
        if not (self.scripts_dir / "phone_webhook_server.py").exists():
            logger.error("Webhook server script not found")
            return False
        
        try:
            # Check if Flask is available
            import flask
            print("✓ Flask is available")
            
            # Create systemd service file (Linux) or launchd plist (macOS)
            if sys.platform.startswith('linux'):
                self.create_systemd_service()
            elif sys.platform == 'darwin':
                self.create_launchd_plist()
            
            print("✅ Webhook server setup complete!")
            print("📁 Generated files:")
            print("  - phone_webhook_server.py")
            print("  - System service files (if applicable)")
            return True
            
        except ImportError:
            logger.error("Flask not found. Please install: pip install flask")
            return False
        except Exception as e:
            logger.error(f"Error setting up webhook server: {e}")
            return False
    
    def create_systemd_service(self):
        """Create systemd service for webhook server (Linux)"""
        service_content = f"""[Unit]
Description=ARIA Phone Webhook Server
After=network.target

[Service]
Type=simple
User={os.environ.get('USER', 'root')}
WorkingDirectory={self.project_root}
ExecStart={sys.executable} {self.scripts_dir}/phone_webhook_server.py --port 5001
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target
"""
        
        service_file = "/etc/systemd/system/aria-webhook.service"
        try:
            with open(service_file, 'w') as f:
                f.write(service_content)
            print(f"✓ Created systemd service: {service_file}")
        except PermissionError:
            logger.warning("Cannot create systemd service (requires root)")
    
    def create_launchd_plist(self):
        """Create launchd plist for webhook server (macOS)"""
        plist_content = f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>com.aria.webhook</string>
    <key>ProgramArguments</key>
    <array>
        <string>{sys.executable}</string>
        <string>{self.scripts_dir}/phone_webhook_server.py</string>
        <string>--port</string>
        <string>5001</string>
    </array>
    <key>RunAtLoad</key>
    <true/>
    <key>KeepAlive</key>
    <true/>
    <key>WorkingDirectory</key>
    <string>{self.project_root}</string>
</dict>
</plist>
"""
        
        plist_file = f"~/Library/LaunchAgents/com.aria.webhook.plist"
        try:
            with open(plist_file, 'w') as f:
                f.write(plist_content)
            print(f"✓ Created launchd plist: {plist_file}")
        except Exception as e:
            logger.warning(f"Cannot create launchd plist: {e}")
    
    def create_startup_scripts(self) -> bool:
        """Create startup scripts for easy launching"""
        print("\n🚀 Creating Startup Scripts...")
        print("=" * 50)
        
        # Create main startup script
        startup_script = f"""#!/bin/bash
# ARIA Phone Automation Startup Script

echo "🚀 Starting ARIA Phone Automation System..."
echo "============================================"

# Set working directory
cd "{self.project_root}"

# Start main ARIA server (port 5000)
echo "Starting main ARIA server on port 5000..."
python flask_app/app.py &

# Start webhook server (port 5001)
echo "Starting webhook server on port 5001..."
python scripts/phone_webhook_server.py --port 5001 &

# Wait a moment for servers to start
sleep 3

echo "✅ ARIA Phone Automation System is running!"
echo "Main server: http://localhost:5000"
echo "Webhook server: http://localhost:5001"
echo ""
echo "To stop all servers, run: pkill -f 'python.*aria'"
"""
        
        startup_file = self.project_root / "start_phone_system.sh"
        try:
            with open(startup_file, 'w') as f:
                f.write(startup_script)
            os.chmod(startup_file, 0o755)
            print(f"✓ Created startup script: {startup_file}")
        except Exception as e:
            logger.error(f"Error creating startup script: {e}")
            return False
        
        # Create Windows batch script
        batch_script = f"""@echo off
echo 🚀 Starting ARIA Phone Automation System...
echo ============================================

cd /d "{self.project_root}"

echo Starting main ARIA server on port 5000...
start "" python flask_app\\app.py

echo Starting webhook server on port 5001...
start "" python scripts\\phone_webhook_server.py --port 5001

timeout /t 3 >nul

echo ✅ ARIA Phone Automation System is running!
echo Main server: http://localhost:5000
echo Webhook server: http://localhost:5001
echo.
echo To stop all servers, run: taskkill /f /im python.exe
pause
"""
        
        batch_file = self.project_root / "start_phone_system.bat"
        try:
            with open(batch_file, 'w') as f:
                f.write(batch_script)
            print(f"✓ Created Windows batch script: {batch_file}")
        except Exception as e:
            logger.error(f"Error creating batch script: {e}")
            return False
        
        print("✅ Startup scripts created!")
        return True
    
    def generate_final_instructions(self) -> bool:
        """Generate final setup instructions"""
        print("\n📋 Generating Final Instructions...")
        print("=" * 50)
        
        instructions = f"""# ARIA Phone Automation - Complete Setup Guide

## 🎉 Setup Complete!

Your ARIA Phone Automation system is now fully configured with:

### 📱 Phone Control Features
- **Message Management**: Send, read, delete, and filter messages
- **Call Handling**: Make, answer, reject, and mute calls
- **App Control**: Open, close, and launch applications
- **System Control**: Volume, brightness, WiFi, Bluetooth
- **Notifications**: Get, clear, and dismiss notifications
- **Advanced Features**: Screenshots, screen recording, DND mode

### 🛠️ System Components
- **Main Server**: http://localhost:5000 (AI interaction)
- **Webhook Server**: http://localhost:5001 (phone responses)
- **Phone Config**: scripts/phone_config.json
- **Control Scripts**: scripts/phone_control.py
- **Platform Support**: Tasker (Android) & Shortcuts (iOS)

## 🚀 Quick Start

### 1. Start the System
```bash
# Linux/Mac
./start_phone_system.sh

# Windows
start_phone_system.bat
```

### 2. Configure Your Phone

#### For Android (Tasker):
1. Install Tasker app
2. Import ARIA_Tasker_Profile.xml
3. Follow TASKER_SETUP.md instructions
4. Enable "Allow external access" in Tasker settings

#### For iOS (Shortcuts):
1. Install Shortcuts app
2. Import generated .shortcut files
3. Follow IOS_SHORTCUTS_SETUP.md instructions
4. Enable "Allow Untrusted Shortcuts" in Settings

### 3. Test the Connection
```bash
# Test main server
curl http://localhost:5000/api/data

# Test webhook server
curl http://localhost:5001/test

# Test phone control
python scripts/phone_control.py
```

## 📲 Phone Automation Examples

### Send a Message
```python
from scripts.phone_control import PhoneController
controller = PhoneController()
controller.send_text_message("+1234567890", "Hello from ARIA!")
```

### Make a Call
```python
controller.make_call("+1234567890")
```

### Get Phone Status
```python
controller.get_phone_status()
```

### Execute a Routine
```python
controller.execute_routine("morning_routine")
```

## 🔧 Configuration

Edit `scripts/phone_config.json` to customize:
- Platform settings (Android/iOS)
- Trusted contacts and blocked numbers
- Security settings
- Automation routines
- Default values for volume, brightness, etc.

## 📊 Monitoring

### View Webhook Responses
```bash
curl http://localhost:5001/responses
```

### Check Phone Status
```bash
curl http://localhost:5001/status
```

### View Logs
- Main server logs: Check Flask console output
- Webhook logs: Check webhook server console output
- Phone automation logs: Check Tasker/Shortcuts app logs

## 🚨 Security Notes

1. **API Keys**: Store securely in environment variables
2. **Network Security**: Only expose ports on trusted networks
3. **Phone Permissions**: Grant minimal necessary permissions to Tasker/Shortcuts
4. **Trusted Contacts**: Configure trusted contacts list in phone_config.json
5. **Confirmation Required**: Enable confirmation for sensitive actions

## 🆘 Troubleshooting

### Common Issues:
1. **Port Already in Use**: Change ports in config files
2. **Tasker Not Responding**: Check "Allow external access" setting
3. **Shortcuts Not Working**: Enable "Allow Untrusted Shortcuts"
4. **Webhook Timeout**: Check network connectivity and firewall settings

### Debug Commands:
```bash
# Check if ports are open
netstat -an | grep :5000
netstat -an | grep :5001

# Test webhook manually
curl -X POST http://localhost:5001/webhook \\
  -H "Content-Type: application/json" \\
  -d '{{"action": "test", "data": "test"}}'
```

## 🔄 Updates and Maintenance

1. **Regular Updates**: Keep Tasker/Shortcuts apps updated
2. **Backup Config**: Backup phone_config.json regularly
3. **Monitor Logs**: Check logs for errors and performance issues
4. **Security Updates**: Keep system and dependencies updated

## 📞 Support

For issues and questions:
1. Check the logs for error messages
2. Verify network connectivity
3. Ensure phone automation apps are properly configured
4. Test with simple commands first
5. Consult platform-specific documentation

---

**⚠️ Important**: This system provides extensive control over your phone. Use responsibly and ensure proper security measures are in place.
"""
        
        instructions_file = self.docs_dir / "PHONE_SETUP_COMPLETE.md"
        try:
            with open(instructions_file, 'w') as f:
                f.write(instructions)
            print(f"✅ Complete setup guide generated: {instructions_file}")
            return True
        except Exception as e:
            logger.error(f"Error generating instructions: {e}")
            return False
    
    def run_complete_setup(self):
        """Run the complete phone setup"""
        print("🚀 ARIA Phone Automation - Complete Setup")
        print("=" * 60)
        print("This will set up your complete phone automation system.")
        print("Estimated time: 5-10 minutes")
        print()
        
        # Check prerequisites
        if not self.check_prerequisites():
            return False
        
        # Setup phone configuration
        if not self.setup_phone_config():
            return False
        
        # Setup platform-specific automation
        platform = input("Platform (android/ios/auto-detect): ").strip().lower()
        
        if platform in ['android', 'auto-detect']:
            if not self.setup_tasker_profiles():
                return False
        
        if platform in ['ios', 'auto-detect']:
            if not self.setup_ios_shortcuts():
                return False
        
        # Setup webhook server
        if not self.setup_webhook_server():
            return False
        
        # Create startup scripts
        if not self.create_startup_scripts():
            return False
        
        # Generate final instructions
        if not self.generate_final_instructions():
            return False
        
        print("\n🎉 COMPLETE SETUP FINISHED!")
        print("=" * 60)
        print("✅ All components have been set up successfully!")
        print()
        print("📁 Generated Files:")
        print("  - Phone configuration (scripts/phone_config.json)")
        print("  - Tasker profiles (ARIA_Tasker_Profile.xml)")
        print("  - iOS Shortcuts (ARIA_*.shortcut)")
        print("  - Webhook server (phone_webhook_server.py)")
        print("  - Startup scripts (start_phone_system.*)")
        print("  - Complete guide (docs/PHONE_SETUP_COMPLETE.md)")
        print()
        print("🚀 Next Steps:")
        print("1. Follow the setup instructions in docs/PHONE_SETUP_COMPLETE.md")
        print("2. Configure your phone automation app (Tasker/iOS Shortcuts)")
        print("3. Start the system using the startup scripts")
        print("4. Test the connection and functionality")
        print()
        print("For support and troubleshooting, see the generated documentation.")
        
        return True

def main():
    """Main function"""
    setup = CompletePhoneSetup()
    
    try:
        success = setup.run_complete_setup()
        if success:
            print("\n✨ ARIA Phone Automation is ready to use!")
        else:
            print("\n❌ Setup failed. Please check the error messages above.")
            sys.exit(1)
    except KeyboardInterrupt:
        print("\n⚠️  Setup interrupted by user")
        sys.exit(1)
    except Exception as e:
        logger.error(f"Setup failed with error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()