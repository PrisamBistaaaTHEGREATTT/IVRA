"""Speech-engine factory."""

from __future__ import annotations

from ivra.config import Settings
from ivra.speech.base import SpeechEngine
from ivra.speech.faster_whisper_engine import FasterWhisperEngine
from ivra.speech.vosk_engine import VoskEngine


def create_speech_engine(settings: Settings) -> SpeechEngine:
    """Create the selected backend without importing its heavy runtime prematurely."""
    if settings.asr_backend == "faster-whisper":
        return FasterWhisperEngine(settings)
    if settings.asr_backend == "vosk":
        return VoskEngine(settings)
    raise ValueError(f"Unsupported speech backend: {settings.asr_backend}")
