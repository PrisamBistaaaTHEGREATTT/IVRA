"""Common speech-engine contract and transcription result model."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True, slots=True)
class Transcription:
    """Text and optional metadata returned by an offline ASR engine."""

    text: str
    language: str = "en"
    language_probability: float | None = None
    no_speech_probability: float | None = None


class SpeechEngine(Protocol):
    """Interface implemented by each speech-recognition backend."""

    def load(self) -> None:
        """Load or download the local model."""

    def transcribe(self, pcm16_audio: bytes, sample_rate: int) -> Transcription:
        """Transcribe a complete mono PCM16 utterance."""
