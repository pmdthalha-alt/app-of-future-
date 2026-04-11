#!/usr/bin/env python3
"""
Speech to Text - Converts audio to text using local or cloud models
"""

from typing import Optional
from pathlib import Path
from utils.logger import get_logger


class SpeechToText:
    """Converts spoken audio to text"""
    
    def __init__(self, config: Optional[dict] = None):
        """
        Initialize Speech-to-Text
        
        Args:
            config: Optional configuration dictionary
        """
        self.config = config or {}
        self.logger = get_logger()
        
        # Settings
        self.language = self.config.get("language", "en")
        self.sample_rate = self.config.get("sample_rate", 16000)
        self.model_path = self.config.get("model_path", "./models/whisper")
        
        # Engine
        self.engine = None
        self.is_initialized = False
        
        self.logger.info("Speech-to-Text initialized")
    
    def initialize(self, use_cloud: bool = False) -> bool:
        """
        Initialize the STT engine
        
        Args:
            use_cloud: Whether to use cloud-based recognition
            
        Returns:
            True if initialized successfully
        """
        if use_cloud:
            return self._initialize_cloud()
        else:
            return self._initialize_local()
    
    def _initialize_local(self) -> bool:
        """Initialize local STT using whisper or similar"""
        try:
            # Try to use whisper for local STT
            import whisper  # type: ignore[import-not-found]
            
            model_size = self.config.get("whisper_model", "base")
            self.engine = whisper.load_model(model_size)
            
            self.is_initialized = True
            self.logger.info(f"Loaded Whisper model: {model_size}")
            return True
            
        except ImportError:
            self.logger.warning("Whisper not available, falling back to speech_recognition")
            return self._initialize_cloud()
        except Exception as e:
            self.logger.error(f"Error loading local STT: {e}")
            return False
    
    def _initialize_cloud(self) -> bool:
        """Initialize cloud-based STT using speech_recognition"""
        try:
            import speech_recognition as sr  # type: ignore[import-not-found]
            
            self.recognizer = sr.Recognizer()
            self.engine = sr
            self.is_initialized = True
            
            self.logger.info("Initialized cloud STT (speech_recognition)")
            return True
            
        except ImportError as e:
            self.logger.error(f"Could not initialize STT: {e}")
            return False
    
    def transcribe(self, audio_data: bytes = None, file_path: str = None) -> Optional[str]:
        """
        Transcribe audio to text
        
        Args:
            audio_data: Raw audio bytes (optional)
            file_path: Path to audio file (optional)
            
        Returns:
            Transcribed text or None
        """
        if not self.is_initialized:
            if not self.initialize():
                return None
        
        try:
            if hasattr(self, 'engine') and hasattr(self.engine, 'load_model'):
                # Using Whisper
                import whisper  # type: ignore[import-not-found]
                import numpy as np  # type: ignore[import-not-found]
                
                if file_path:
                    result = self.engine.transcribe(file_path)
                    return result["text"]
                elif audio_data:
                    # Save to temp file
                    import tempfile
                    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
                        f.write(audio_data)
                        temp_path = f.name
                    
                    result = self.engine.transcribe(temp_path)
                    Path(temp_path).unlink()
                    return result["text"]
            else:
                # Using speech_recognition
                import speech_recognition as sr  # type: ignore[import-not-found]
                
                if file_path:
                    with sr.AudioFile(file_path) as source:
                        audio = self.recognizer.record(source)
                elif audio_data:
                    audio = sr.AudioData(audio_data, self.sample_rate, 2)
                else:
                    # Listen from microphone
                    with sr.Microphone() as source:
                        self.recognizer.adjust_for_ambient_noise(source)
                        audio = self.recognizer.listen(source)
                
                text = self.recognizer.recognize_google(audio, language=self.language)
                return text
                
        except Exception as e:
            self.logger.error(f"Transcription error: {e}")
            return None
    
    def transcribe_microphone(self, timeout: int = 5) -> Optional[str]:
        """
        Listen to microphone and transcribe
        
        Args:
            timeout: Seconds to wait for speech
            
        Returns:
            Transcribed text or None
        """
        if not self.is_initialized:
            if not self.initialize():
                return None
        
        try:
            import speech_recognition as sr  # type: ignore[import-not-found]
            
            with sr.Microphone() as source:
                self.recognizer.adjust_for_ambient_noise(source)
                self.logger.debug("Listening...")
                
                audio = self.recognizer.listen(source, timeout=timeout)
                text = self.recognizer.recognize_google(audio, language=self.language)
                
                self.logger.info(f"Transcribed: {text}")
                return text
                
        except sr.WaitTimeoutError:
            self.logger.warning("Microphone timeout")
            return None
        except sr.UnknownValueError:
            self.logger.warning("Could not understand speech")
            return None
        except Exception as e:
            self.logger.error(f"Microphone error: {e}")
            return None
    
    def set_language(self, language: str):
        """
        Set the language for recognition
        
        Args:
            language: Language code (e.g., 'en', 'es', 'fr')
        """
        self.language = language
        self.logger.info(f"STT language set to: {language}")
    
    def close(self):
        """Clean up resources"""
        self.is_initialized = False
        self.logger.debug("STT closed")