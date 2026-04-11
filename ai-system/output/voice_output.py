#!/usr/bin/env python3
"""
Voice Output - Handles text-to-speech and audio playback
"""

from typing import Optional
from pathlib import Path
from utils.logger import get_logger


class VoiceOutput:
    """Handles voice output using text-to-speech"""
    
    def __init__(self, config: Optional[dict] = None):
        """
        Initialize Voice Output handler
        
        Args:
            config: Optional configuration dictionary
        """
        self.config = config or {}
        self.logger = get_logger()
        
        # Voice settings
        self.rate = self.config.get("speech_rate", 150)
        self.volume = self.config.get("volume", 0.9)
        self.language = self.config.get("language", "en")
        
        # TTS engine
        self.tts_engine = None
        self.is_initialized = False
        
        self.logger.info("Voice Output initialized")
    
    def initialize(self) -> bool:
        """
        Initialize the text-to-speech system
        
        Returns:
            True if initialized successfully, False otherwise
        """
        try:
            import pyttsx3  # type: ignore[import-not-found]
            
            self.tts_engine = pyttsx3.init()
            
            # Configure engine
            self.tts_engine.setProperty('rate', self.rate)
            self.tts_engine.setProperty('volume', self.volume)
            
            # Set voice if available
            voices = self.tts_engine.getProperty('voices')
            if voices:
                # Try to find an English voice
                for voice in voices:
                    if self.language in voice.languages:
                        self.tts_engine.setProperty('voice', voice.id)
                        break
            
            self.is_initialized = True
            self.logger.info("TTS engine initialized")
            return True
            
        except ImportError as e:
            self.logger.warning(f"Could not initialize TTS: {e}")
            self.logger.info("Voice output will be disabled. Install pyttsx3 to enable.")
            return False
    
    def speak(self, text: str, block: bool = True) -> bool:
        """
        Speak text using text-to-speech
        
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
            if block:
                self.tts_engine.say(text)
                self.tts_engine.runAndWait()
            else:
                self.tts_engine.say(text)
                self.tts_engine.startLoop(False)
            
            self.logger.debug(f"Speaking: {text[:50]}...")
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
            # pyttsx3 doesn't support direct file saving,
            # so we'll use gTTS as an alternative
            from gtts import gTTS  # type: ignore[import-not-found]
            
            tts = gTTS(text=text, lang=self.language)
            tts.save(str(file_path))
            
            self.logger.info(f"Saved speech to: {file_path}")
            return True
            
        except ImportError:
            self.logger.warning("gTTS not available for file saving")
            return False
        except Exception as e:
            self.logger.error(f"Error saving to file: {e}")
            return False
    
    def play_audio_file(self, file_path: str) -> bool:
        """
        Play an audio file
        
        Args:
            file_path: Path to audio file
            
        Returns:
            True if played successfully
        """
        try:
            from playsound import playsound  # type: ignore[import-not-found]
            playsound(str(file_path))
            return True
        except ImportError:
            self.logger.warning("playsound not installed")
            return False
        except Exception as e:
            self.logger.error(f"Error playing audio: {e}")
            return False
    
    def stop(self):
        """Stop current speech"""
        if self.is_initialized and self.tts_engine:
            try:
                self.tts_engine.stop()
            except Exception as e:
                self.logger.warning(f"Error stopping TTS: {e}")
    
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
            voices = self.tts_engine.getProperty('voices')
            return [
                {
                    "id": voice.id,
                    "name": voice.name,
                    "languages": [str(l) for l in voice.languages],
                    "gender": getattr(voice, 'gender', 'unknown')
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
            self.tts_engine.setProperty('voice', voice_id)
            return True
        except Exception as e:
            self.logger.error(f"Error setting voice: {e}")
            return False
    
    def close(self):
        """Clean up TTS resources"""
        if self.is_initialized and self.tts_engine:
            try:
                self.tts_engine.stop()
                self.tts_engine.quit()
            except Exception:
                pass
        self.is_initialized = False