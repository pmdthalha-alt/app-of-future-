#!/usr/bin/env python3
"""
Text to Speech - Converts text to spoken audio
"""

from typing import Optional
from pathlib import Path
from utils.logger import get_logger


class TextToSpeech:
    """Converts text to spoken audio"""
    
    def __init__(self, config: Optional[dict] = None):
        """
        Initialize Text-to-Speech
        
        Args:
            config: Optional configuration dictionary
        """
        self.config = config or {}
        self.logger = get_logger()
        
        # Settings
        self.language = self.config.get("language", "en")
        self.rate = self.config.get("speech_rate", 150)
        self.volume = self.config.get("volume", 0.9)
        
        # Engine
        self.engine = None
        self.is_initialized = False
        
        self.logger.info("Text-to-Speech initialized")
    
    def initialize(self) -> bool:
        """
        Initialize the TTS engine
        
        Returns:
            True if initialized successfully
        """
        try:
            import pyttsx3  # type: ignore[import-not-found]
            
            self.engine = pyttsx3.init()
            self.engine.setProperty('rate', self.rate)
            self.engine.setProperty('volume', self.volume)
            
            # Set voice
            voices = self.engine.getProperty('voices')
            if voices:
                for voice in voices:
                    if self.language in str(voice.languages).lower():
                        self.engine.setProperty('voice', voice.id)
                        break
            
            self.is_initialized = True
            self.logger.info("TTS engine initialized (pyttsx3)")
            return True
            
        except ImportError:
            self.logger.warning("pyttsx3 not available, trying gTTS")
            return self._initialize_gtts()
        except Exception as e:
            self.logger.error(f"Error initializing TTS: {e}")
            return False
    
    def _initialize_gtts(self) -> bool:
        """Initialize using gTTS (Google TTS)"""
        try:
            from gtts import gTTS  # type: ignore[import-not-found]
            self.engine = gTTS
            self.is_initialized = True
            self.logger.info("TTS initialized (gTTS)")
            return True
        except ImportError:
            self.logger.error("gTTS not available either")
            return False
    
    def speak(self, text: str, block: bool = True) -> bool:
        """
        Speak text
        
        Args:
            text: Text to speak
            block: Whether to block until speech is complete
            
        Returns:
            True if speech started successfully
        """
        if not text:
            return False
        
        if not self.is_initialized:
            if not self.initialize():
                return False
        
        try:
            if hasattr(self.engine, 'say'):
                # Using pyttsx3
                self.engine.say(text)
                if block:
                    self.engine.runAndWait()
                return True
            else:
                # Using gTTS - need to save and play
                import tempfile
                from playsound import playsound  # type: ignore[import-not-found]
                
                with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as f:
                    temp_path = f.name
                
                tts = self.engine(text=text, lang=self.language)
                tts.save(temp_path)
                playsound(temp_path)
                Path(temp_path).unlink()
                return True
                
        except Exception as e:
            self.logger.error(f"TTS error: {e}")
            return False
    
    def speak_async(self, text: str) -> bool:
        """
        Speak text asynchronously
        
        Args:
            text: Text to speak
            
        Returns:
            True if speech started successfully
        """
        return self.speak(text, block=False)
    
    def save_to_file(self, text: str, file_path: str) -> bool:
        """
        Save speech to audio file
        
        Args:
            text: Text to convert to speech
            file_path: Path to save audio file
            
        Returns:
            True if saved successfully
        """
        if not text:
            return False
        
        if not self.is_initialized:
            if not self.initialize():
                return False
        
        try:
            if hasattr(self.engine, 'save_to_wav_file'):
                # pyttsx3
                self.engine.save_to_wav_file(text, str(file_path))
                return True
            else:
                # gTTS
                tts = self.engine(text=text, lang=self.language)
                tts.save(str(file_path))
                return True
                
        except Exception as e:
            self.logger.error(f"Error saving TTS to file: {e}")
            return False
    
    def get_available_voices(self) -> list:
        """
        Get list of available voices
        
        Returns:
            List of voice information dictionaries
        """
        if not self.is_initialized:
            if not self.initialize():
                return []
        
        try:
            voices = self.engine.getProperty('voices')
            return [
                {
                    "id": voice.id,
                    "name": voice.name,
                    "languages": [str(l) for l in voice.languages],
                }
                for voice in voices
            ]
        except Exception as e:
            self.logger.error(f"Error getting voices: {e}")
            return []
    
    def set_voice(self, voice_id: str) -> bool:
        """
        Set the voice to use
        
        Args:
            voice_id: ID of the voice to use
            
        Returns:
            True if voice was set successfully
        """
        if not self.is_initialized:
            if not self.initialize():
                return False
        
        try:
            self.engine.setProperty('voice', voice_id)
            return True
        except Exception as e:
            self.logger.error(f"Error setting voice: {e}")
            return False
    
    def set_rate(self, rate: int):
        """
        Set speech rate
        
        Args:
            rate: Words per minute
        """
        self.rate = rate
        if self.is_initialized and hasattr(self.engine, 'setProperty'):
            self.engine.setProperty('rate', rate)
    
    def set_volume(self, volume: float):
        """
        Set volume
        
        Args:
            volume: Volume level (0.0 to 1.0)
        """
        self.volume = max(0.0, min(1.0, volume))
        if self.is_initialized and hasattr(self.engine, 'setProperty'):
            self.engine.setProperty('volume', self.volume)
    
    def stop(self):
        """Stop current speech"""
        if self.is_initialized and hasattr(self.engine, 'stop'):
            try:
                self.engine.stop()
            except Exception as e:
                self.logger.warning(f"Error stopping TTS: {e}")
    
    def close(self):
        """Clean up resources"""
        if self.is_initialized and hasattr(self.engine, 'stop'):
            try:
                self.engine.stop()
                self.engine.quit()
            except Exception:
                pass
        self.is_initialized = False