#!/usr/bin/env python3
"""
Voice Input - Handles microphone input and speech-to-text conversion
"""

from typing import Optional
from pathlib import Path
from utils.logger import get_logger


class VoiceInput:
    """Handles voice input from microphone"""
    
    def __init__(self, config: Optional[dict] = None):
        """
        Initialize Voice Input handler
        
        Args:
            config: Optional configuration dictionary
        """
        self.config = config or {}
        self.logger = get_logger()
        
        # Audio settings
        self.sample_rate = self.config.get("sample_rate", 16000)
        self.chunk_size = self.config.get("chunk_size", 1024)
        self.device_index = self.config.get("device_index", None)
        
        # Speech-to-text engine
        self.stt_engine = None
        self.is_initialized = False
        
        self.logger.info("Voice Input initialized")
    
    def initialize(self) -> bool:
        """
        Initialize the voice input system
        
        Returns:
            True if initialized successfully, False otherwise
        """
        try:
            # Try to import speech recognition
            import speech_recognition as sr  # type: ignore[import-not-found]
            
            self.recognizer = sr.Recognizer()
            self.stt_engine = sr
            
            # Try to import pyaudio for microphone access
            import pyaudio  # type: ignore[import-not-found]
            self.pyaudio = pyaudio
            
            self.is_initialized = True
            self.logger.info("Voice input system initialized")
            return True
            
        except ImportError as e:
            self.logger.warning(f"Could not initialize voice input: {e}")
            self.logger.info("Voice input will be disabled. Install pyaudio and speechrecognition to enable.")
            return False
    
    def listen(self, timeout: int = 5, phrase_time_limit: int = 10) -> Optional[str]:
        """
        Listen for voice input and convert to text
        
        Args:
            timeout: Seconds to wait for speech to start
            phrase_time_limit: Maximum seconds for the phrase
            
        Returns:
            Recognized text or None
        """
        if not self.is_initialized:
            if not self.initialize():
                return None
        
        try:
            with self.stt_engine.Microphone() as source:
                # Adjust for ambient noise
                self.recognizer.adjust_for_ambient_noise(source, duration=0.5)
                
                self.logger.debug("Listening for speech...")
                
                # Listen for audio
                audio = self.recognizer.listen(
                    source, 
                    timeout=timeout,
                    phrase_time_limit=phrase_time_limit
                )
                
                self.logger.debug("Audio captured, recognizing...")
                
                # Recognize speech using Google's free API
                text = self.recognizer.recognize_google(audio)
                
                self.logger.info(f"Recognized speech: {text}")
                return text
                
        except self.stt_engine.WaitTimeoutError:
            self.logger.warning("No speech detected within timeout")
            return None
        except self.stt_engine.UnknownValueError:
            self.logger.warning("Could not understand audio")
            return None
        except self.stt_engine.RequestError as e:
            self.logger.error(f"Speech recognition error: {e}")
            return None
        except Exception as e:
            self.logger.error(f"Unexpected error during voice input: {e}")
            return None
    
    def listen_to_file(self, file_path: str) -> Optional[str]:
        """
        Recognize speech from an audio file
        
        Args:
            file_path: Path to audio file
            
        Returns:
            Recognized text or None
        """
        if not self.is_initialized:
            if not self.initialize():
                return None
        
        try:
            with self.stt_engine.AudioFile(file_path) as source:
                audio = self.recognizer.record(source)
                
            text = self.recognizer.recognize_google(audio)
            self.logger.info(f"Recognized from file: {text}")
            return text
            
        except Exception as e:
            self.logger.error(f"Error recognizing audio file: {e}")
            return None
    
    def is_microphone_available(self) -> bool:
        """
        Check if a microphone is available
        
        Returns:
            True if microphone is available
        """
        if not self.is_initialized:
            if not self.initialize():
                return False
        
        try:
            import speech_recognition as sr  # type: ignore[import-not-found]
            mics = sr.Microphone.list_microphone_names()
            return len(mics) > 0
        except Exception:
            return False
    
    def get_available_microphones(self) -> list:
        """
        Get list of available microphones
        
        Returns:
            List of microphone names
        """
        if not self.is_initialized:
            if not self.initialize():
                return []
        
        try:
            import speech_recognition as sr  # type: ignore[import-not-found]
            return sr.Microphone.list_microphone_names()
        except Exception:
            return []
    
    def close(self):
        """Clean up voice input resources"""
        self.logger.debug("Closing voice input")
        # Resources will be cleaned up automatically
        self.is_initialized = False