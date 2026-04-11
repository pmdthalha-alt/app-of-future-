#!/usr/bin/env python3
"""
AI System - Main Entry Point
Starts the AI system, loads the model, and runs the main loop.
"""

import json
import sys
import os
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent))

from core.brain import Brain
from core.memory_manager import MemoryManager
from core.personality_loader import PersonalityLoader
from interface.cli_interface import CLIInterface
from interface.app_interface import AppInterface
from utils.logger import setup_logger, get_logger


def load_config():
    """Load configuration from config.json"""
    config_path = Path(__file__).parent / "config.json"
    with open(config_path, "r") as f:
        return json.load(f)


def main():
    """Main entry point for the AI system"""
    # Load configuration
    config = load_config()
    
    # Setup logging
    logger = setup_logger(config)
    logger.info("Starting AI System...")
    
    try:
        # Initialize components
        logger.info("Loading personality...")
        personality = PersonalityLoader("personality/personality.txt", "personality/rules.txt")
        
        logger.info("Initializing memory manager...")
        memory = MemoryManager(config["memory"])
        
        logger.info("Initializing brain...")
        brain = Brain(config["model"], personality, memory)
        
        # Determine interface type
        interface_type = config["interface"]["default"]
        
        if interface_type == "cli":
            logger.info("Starting CLI interface...")
            interface = CLIInterface(brain, config)
            interface.run()
        elif interface_type == "app":
            logger.info("Starting app interface...")
            interface = AppInterface(brain, config)
            interface.run()
        else:
            logger.error(f"Unknown interface type: {interface_type}")
            print("Usage: python main.py [cli|app]")
            sys.exit(1)
            
    except KeyboardInterrupt:
        logger.info("Shutting down AI System...")
    except Exception as e:
        logger.error(f"Fatal error: {e}")
        raise


if __name__ == "__main__":
    main()