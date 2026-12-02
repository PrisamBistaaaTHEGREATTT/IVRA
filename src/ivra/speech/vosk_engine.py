"""Optional Vosk fallback engine, retained for lightweight offline recognition."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from ivra.config import Settings
from ivra.speech.base import Transcription


class VoskEngine:
    """Use the original Vosk model when explicitly selected in the environment."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self._model: Any | None = None

    def load(self) -> None:
        """Load the Vosk model after verifying the optional package and model directory."""
        if self._model is not None:
            return
        try:
            from vosk import Model
        except ImportError as exc:
            raise RuntimeError(
                "Vosk fallback is not installed. Run: pip install -r requirements-vosk.txt"
            ) from exc

        model_dir: Path = self.settings.vosk_model_dir
        if not model_dir.is_dir():
            raise FileNotFoundError(
                f"Vosk model not found at {model_dir}. Run download_vosk_model.bat first."
            )
        self._model = Model(str(model_dir))

    def transcribe(self, pcm16_audio: bytes, sample_rate: int) -> Transcription:
        """Transcribe a complete utterance with the original Vosk model."""
        if self._model is None:
            self.load()
        if sample_rate != 16000:
            raise ValueError("Vosk engine expects 16 kHz audio.")
        if not pcm16_audio:
            return Transcription(text="")

        from vosk import KaldiRecognizer

        recognizer = KaldiRecognizer(self._model, sample_rate)
        recognizer.SetWords(True)
        recognizer.AcceptWaveform(pcm16_audio)
        result = json.loads(recognizer.FinalResult())
        words = result.get("result", [])
        confidence = (
            sum(float(word.get("conf", 0.0)) for word in words) / len(words) if words else None
        )
        return Transcription(text=result.get("text", "").strip(), language="en",
                             language_probability=confidence)
