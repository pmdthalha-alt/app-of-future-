#!/usr/bin/env python3
"""
Helpers - Common helper functions
"""

from datetime import datetime
from typing import Any, Dict, List, Optional, Union
import re
import json
from pathlib import Path


def format_timestamp(dt: Optional[datetime] = None, format_str: str = "%Y-%m-%d %H:%M:%S") -> str:
    """
    Format a datetime object as a string
    
    Args:
        dt: Datetime object (defaults to now)
        format_str: Format string
        
    Returns:
        Formatted timestamp string
    """
    if dt is None:
        dt = datetime.now()
    return dt.strftime(format_str)


def parse_timestamp(timestamp_str: str, format_str: str = "%Y-%m-%d %H:%M:%S") -> datetime:
    """
    Parse a timestamp string to datetime
    
    Args:
        timestamp_str: Timestamp string
        format_str: Format string
        
    Returns:
        Parsed datetime object
    """
    return datetime.strptime(timestamp_str, format_str)


def truncate_text(text: str, max_length: int = 100, suffix: str = "...") -> str:
    """
    Truncate text to a maximum length
    
    Args:
        text: Text to truncate
        max_length: Maximum length
        suffix: Suffix to add if truncated
        
    Returns:
        Truncated text
    """
    if not text or len(text) <= max_length:
        return text
    
    return text[:max_length - len(suffix)] + suffix


def safe_json_load(file_path: Union[str, Path], default: Any = None) -> Any:
    """
    Safely load JSON from a file
    
    Args:
        file_path: Path to JSON file
        default: Default value if file doesn't exist or is invalid
        
    Returns:
        Parsed JSON data or default value
    """
    try:
        with open(file_path, 'r') as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return default if default is not None else {}


def safe_json_dump(data: Any, file_path: Union[str, Path], indent: int = 2) -> bool:
    """
    Safely dump data to a JSON file
    
    Args:
        data: Data to save
        file_path: Path to JSON file
        indent: JSON indentation level
        
    Returns:
        True if successful, False otherwise
    """
    try:
        path = Path(file_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(path, 'w') as f:
            json.dump(data, f, indent=indent, ensure_ascii=False)
        
        return True
    except Exception:
        return False


def normalize_text(text: str) -> str:
    """
    Normalize text by removing extra whitespace and special characters
    
    Args:
        text: Text to normalize
        
    Returns:
        Normalized text
    """
    if not text:
        return ""
    
    # Remove extra whitespace
    text = re.sub(r'\s+', ' ', text)
    
    # Remove special characters but keep basic punctuation
    text = re.sub(r'[^\w\s.,!?\'"-]', '', text)
    
    return text.strip()


def extract_mentions(text: str) -> List[str]:
    """
    Extract @mentions from text
    
    Args:
        text: Text to search
        
    Returns:
        List of mentioned names
    """
    return re.findall(r'@(\w+)', text)


def extract_hashtags(text: str) -> List[str]:
    """
    Extract #hashtags from text
    
    Args:
        text: Text to search
        
    Returns:
        List of hashtags
    """
    return re.findall(r'#(\w+)', text)


def is_question(text: str) -> bool:
    """
    Check if text is a question
    
    Args:
        text: Text to check
        
    Returns:
        True if text is a question
    """
    if not text:
        return False
    
    text = text.strip()
    
    # Check for question mark
    if text.endswith('?'):
        return True
    
    # Check for question words at the start
    question_words = ['what', 'who', 'when', 'where', 'why', 'how', 'is', 'are', 'do', 'does', 'can', 'could', 'would', 'should']
    first_word = text.split()[0].lower() if text else ''
    
    return first_word in question_words


def calculate_similarity(text1: str, text2: str) -> float:
    """
    Calculate similarity between two texts (simple Jaccard similarity)
    
    Args:
        text1: First text
        text2: Second text
        
    Returns:
        Similarity score between 0 and 1
    """
    if not text1 or not text2:
        return 0.0
    
    words1 = set(text1.lower().split())
    words2 = set(text2.lower().split())
    
    intersection = words1 & words2
    union = words1 | words2
    
    if not union:
        return 0.0
    
    return len(intersection) / len(union)


def batch_items(items: List[Any], batch_size: int) -> List[List[Any]]:
    """
    Split a list into batches
    
    Args:
        items: List of items
        batch_size: Size of each batch
        
    Returns:
        List of batches
    """
    return [items[i:i + batch_size] for i in range(0, len(items), batch_size)]


def flatten_list(nested_list: List[List[Any]]) -> List[Any]:
    """
    Flatten a nested list
    
    Args:
        nested_list: Nested list to flatten
        
    Returns:
        Flattened list
    """
    return [item for sublist in nested_list for item in sublist]


def merge_dicts(dict1: Dict, dict2: Dict, recursive: bool = True) -> Dict:
    """
    Merge two dictionaries
    
    Args:
        dict1: First dictionary
        dict2: Second dictionary
        recursive: Whether to merge nested dictionaries recursively
        
    Returns:
        Merged dictionary
    """
    result = dict1.copy()
    
    for key, value in dict2.items():
        if key in result and recursive and isinstance(result[key], dict) and isinstance(value, dict):
            result[key] = merge_dicts(result[key], value, recursive)
        else:
            result[key] = value
    
    return result


def get_file_size(file_path: Union[str, Path]) -> int:
    """
    Get file size in bytes
    
    Args:
        file_path: Path to file
        
    Returns:
        File size in bytes
    """
    try:
        return Path(file_path).stat().st_size
    except (FileNotFoundError, OSError):
        return 0


def format_file_size(size_bytes: int) -> str:
    """
    Format file size in human-readable format
    
    Args:
        size_bytes: Size in bytes
        
    Returns:
        Formatted size string
    """
    for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
        if abs(size_bytes) < 1024.0:
            return f"{size_bytes:.1f} {unit}"
        size_bytes /= 1024.0
    return f"{size_bytes:.1f} PB"