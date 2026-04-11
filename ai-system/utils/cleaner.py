#!/usr/bin/env python3
"""
Cleaner - Text cleaning and preprocessing utilities
"""

import re
import string
from typing import Optional, List
from utils.logger import get_logger


class TextCleaner:
    """Handles text cleaning and preprocessing"""
    
    def __init__(self):
        """Initialize Text Cleaner"""
        self.logger = get_logger()
        
        # Common text patterns to remove
        self.url_pattern = re.compile(r'https?://\S+|www\.\S+')
        self.email_pattern = re.compile(r'\S+@\S+\.\S+')
        self.mention_pattern = re.compile(r'@\w+')
        self.hashtag_pattern = re.compile(r'#\w+')
        self.multispace_pattern = re.compile(r'\s+')
        
        # Profanity filter (basic)
        self.profanity_words = set()
    
    def clean_input(self, text: str, remove_urls: bool = True, remove_mentions: bool = False) -> Optional[str]:
        """
        Clean input text
        
        Args:
            text: Raw input text
            remove_urls: Whether to remove URLs
            remove_mentions: Whether to remove @mentions
            
        Returns:
            Cleaned text or None if text is empty after cleaning
        """
        if not text or not text.strip():
            return None
        
        cleaned = text.strip()
        
        # Remove URLs
        if remove_urls:
            cleaned = self.url_pattern.sub('', cleaned)
        
        # Remove email addresses
        cleaned = self.email_pattern.sub('[email]', cleaned)
        
        # Remove mentions if requested
        if remove_mentions:
            cleaned = self.mention_pattern.sub('', cleaned)
        
        # Normalize whitespace
        cleaned = self.multispace_pattern.sub(' ', cleaned)
        
        # Remove control characters
        cleaned = ''.join(char for char in cleaned if ord(char) >= 32 or char in '\n\r\t')
        
        # Strip again after cleaning
        cleaned = cleaned.strip()
        
        if not cleaned:
            return None
        
        return cleaned
    
    def clean_output(self, text: str) -> str:
        """
        Clean output text before display
        
        Args:
            text: Raw output text
            
        Returns:
            Cleaned output text
        """
        if not text:
            return ""
        
        cleaned = text.strip()
        
        # Remove leading/trailing whitespace on each line
        lines = cleaned.split('\n')
        lines = [line.strip() for line in lines]
        cleaned = '\n'.join(lines)
        
        # Remove multiple blank lines
        cleaned = re.sub(r'\n{3,}', '\n\n', cleaned)
        
        # Remove trailing punctuation duplication
        cleaned = re.sub(r'[.]{2,}', '.', cleaned)
        cleaned = re.sub(r'[!]{2,}', '!', cleaned)
        cleaned = re.sub(r'[?]{2,}', '?', cleaned)
        
        # Fix common spacing issues
        cleaned = re.sub(r'\s+([.,!?;:])', r'\1', cleaned)
        cleaned = re.sub(r'([([{<])\s+', r'\1', cleaned)
        cleaned = re.sub(r'\s+([)\]}>])', r'\1', cleaned)
        
        return cleaned
    
    def remove_special_characters(self, text: str, keep_punctuation: bool = True) -> str:
        """
        Remove special characters from text
        
        Args:
            text: Input text
            keep_punctuation: Whether to keep basic punctuation
            
        Returns:
            Text with special characters removed
        """
        if keep_punctuation:
            # Keep basic punctuation
            allowed = set(string.ascii_letters + string.digits + string.punctuation + ' ')
            return ''.join(char for char in text if char in allowed)
        else:
            return re.sub(r'[^\w\s]', '', text)
    
    def normalize_whitespace(self, text: str) -> str:
        """
        Normalize whitespace in text
        
        Args:
            text: Input text
            
        Returns:
            Text with normalized whitespace
        """
        # Replace tabs and newlines with spaces
        text = text.replace('\t', ' ').replace('\n', ' ').replace('\r', ' ')
        
        # Replace multiple spaces with single space
        text = self.multispace_pattern.sub(' ', text)
        
        return text.strip()
    
    def lowercase(self, text: str) -> str:
        """
        Convert text to lowercase
        
        Args:
            text: Input text
            
        Returns:
            Lowercase text
        """
        return text.lower()
    
    def remove_stop_words(self, text: str, language: str = 'en') -> str:
        """
        Remove common stop words from text
        
        Args:
            text: Input text
            language: Language code
            
        Returns:
            Text with stop words removed
        """
        # Basic English stop words
        stop_words = {
            'a', 'an', 'the', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for',
            'of', 'with', 'by', 'from', 'is', 'are', 'was', 'were', 'be', 'been',
            'being', 'have', 'has', 'had', 'do', 'does', 'did', 'will', 'would',
            'could', 'should', 'may', 'might', 'shall', 'can', 'this', 'that',
            'these', 'those', 'i', 'me', 'my', 'myself', 'we', 'our', 'ours',
            'ourselves', 'you', 'your', 'yours', 'yourself', 'yourselves', 'he',
            'him', 'his', 'himself', 'she', 'her', 'hers', 'herself', 'it', 'its',
            'itself', 'they', 'them', 'their', 'theirs', 'themselves', 'what',
            'which', 'who', 'whom', 'when', 'where', 'why', 'how', 'all', 'both',
            'each', 'few', 'more', 'most', 'other', 'some', 'such', 'no', 'nor',
            'not', 'only', 'own', 'same', 'so', 'than', 'too', 'very', 'just'
        }
        
        words = text.split()
        filtered_words = [word for word in words if word.lower() not in stop_words]
        
        return ' '.join(filtered_words)
    
    def tokenize(self, text: str) -> List[str]:
        """
        Tokenize text into words
        
        Args:
            text: Input text
            
        Returns:
            List of tokens
        """
        # Simple word tokenization
        return re.findall(r'\b\w+\b', text.lower())
    
    def detokenize(self, tokens: List[str]) -> str:
        """
        Join tokens back into text
        
        Args:
            tokens: List of tokens
            
        Returns:
            Joined text
        """
        return ' '.join(tokens)
    
    def fix_common_typos(self, text: str) -> str:
        """
        Fix common typos
        
        Args:
            text: Input text
            
        Returns:
            Text with common typos fixed
        """
        common_typos = {
            'teh': 'the',
            'recieve': 'receive',
            'occured': 'occurred',
            'seperate': 'separate',
            'definately': 'definitely',
            'occurence': 'occurrence',
            'begining': 'beginning',
            'untill': 'until',
            'thier': 'their',
            'acheive': 'achieve',
            'neccessary': 'necessary',
            'accomodate': 'accommodate',
        }
        
        words = text.split()
        fixed_words = []
        
        for word in words:
            # Check lowercase version but preserve original case
            lower_word = word.lower()
            if lower_word in common_typos:
                # Preserve case
                if word.isupper():
                    fixed_words.append(common_typos[lower_word].upper())
                elif word[0].isupper():
                    fixed_words.append(common_typos[lower_word].capitalize())
                else:
                    fixed_words.append(common_typos[lower_word])
            else:
                fixed_words.append(word)
        
        return ' '.join(fixed_words)
    
    def is_valid_text(self, text: str, min_length: int = 1, max_length: int = 10000) -> bool:
        """
        Check if text is valid
        
        Args:
            text: Input text
            min_length: Minimum length
            max_length: Maximum length
            
        Returns:
            True if text is valid
        """
        if not text or not text.strip():
            return False
        
        if len(text) < min_length:
            return False
        
        if len(text) > max_length:
            return False
        
        # Check if text is just special characters
        if re.match(r'^[\s\W]+$', text):
            return False
        
        return True