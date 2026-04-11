#!/usr/bin/env python3
"""
Logger - Logging utility for the AI system
"""

import logging
import sys
from pathlib import Path
from typing import Optional, Dict, Any
from datetime import datetime


# Global logger instance
_logger = None


def setup_logger(config: Dict[str, Any]) -> logging.Logger:
    """
    Setup and configure the logger
    
    Args:
        config: Configuration dictionary with logging settings
        
    Returns:
        Configured logger instance
    """
    global _logger
    
    if _logger is not None:
        return _logger
    
    # Get logging config
    log_config = config.get("logging", {})
    level = getattr(logging, log_config.get("level", "INFO").upper())
    log_file = log_config.get("file", "./logs/ai_system.log")
    max_size = log_config.get("max_size_mb", 10) * 1024 * 1024
    
    # Create logger
    _logger = logging.getLogger("ai_system")
    _logger.setLevel(level)
    
    # Avoid adding handlers multiple times
    if _logger.handlers:
        return _logger
    
    # Create formatters
    file_formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    console_formatter = logging.Formatter(
        '%(levelname)s - %(message)s',
        datefmt='%H:%M:%S'
    )
    
    # File handler with rotation
    try:
        log_path = Path(log_file)
        log_path.parent.mkdir(parents=True, exist_ok=True)
        
        from logging.handlers import RotatingFileHandler
        file_handler = RotatingFileHandler(
            log_file,
            maxBytes=max_size,
            backupCount=3,
            encoding='utf-8'
        )
        file_handler.setLevel(level)
        file_handler.setFormatter(file_formatter)
        _logger.addHandler(file_handler)
    except Exception as e:
        print(f"Warning: Could not setup log file: {e}")
    
    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(level)
    console_handler.setFormatter(console_formatter)
    _logger.addHandler(console_handler)
    
    _logger.info("Logger initialized")
    
    return _logger


def get_logger() -> logging.Logger:
    """
    Get the logger instance
    
    Returns:
        Logger instance (creates a basic one if not configured)
    """
    global _logger
    
    if _logger is None:
        # Create a basic logger if setup_logger wasn't called
        _logger = logging.getLogger("ai_system")
        _logger.setLevel(logging.INFO)
        
        if not _logger.handlers:
            console_handler = logging.StreamHandler(sys.stdout)
            console_handler.setFormatter(logging.Formatter('%(levelname)s - %(message)s'))
            _logger.addHandler(console_handler)
    
    return _logger


def set_log_level(level: str):
    """
    Set the logging level
    
    Args:
        level: Log level string (DEBUG, INFO, WARNING, ERROR, CRITICAL)
    """
    global _logger
    if _logger is not None:
        _logger.setLevel(getattr(logging, level.upper(), logging.INFO))


def log_function_call(func):
    """
    Decorator to log function calls
    
    Usage:
        @log_function_call
        def my_function(arg1, arg2):
            pass
    """
    import functools
    
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        logger = get_logger()
        logger.debug(f"Calling {func.__name__} with args: {args}, kwargs: {kwargs}")
        
        try:
            result = func(*args, **kwargs)
            logger.debug(f"{func.__name__} returned: {result}")
            return result
        except Exception as e:
            logger.error(f"{func.__name__} raised exception: {e}")
            raise
    
    return wrapper


def log_execution_time(func):
    """
    Decorator to log function execution time
    
    Usage:
        @log_execution_time
        def slow_function():
            pass
    """
    import functools
    import time
    
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        logger = get_logger()
        start_time = time.time()
        
        try:
            result = func(*args, **kwargs)
            return result
        finally:
            elapsed_time = time.time() - start_time
            logger.debug(f"{func.__name__} took {elapsed_time:.4f} seconds")
    
    return wrapper