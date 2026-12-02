"""Faster-Whisper CPU/INT8 engine for higher-quality offline English transcription."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

import numpy as np

from ivra.config import Settings
from ivra.speech.base import Transcription

logger = logging.getLogger(__name__)


class FasterWhisperEngine:
    """Run Whisper small.en locally through CTranslate2 CPU INT8 inference."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self._model: Any | None = None

    def load(self) -> None:
        """Load the configured model, downloading it into the project model cache once."""
        if self._model is not None:
            return
        try:
            from faster_whisper import WhisperModel
        except ImportError as exc:
            raise RuntimeError(
                "Faster-Whisper is not installed. Run setup.bat or install requirements.txt."
            ) from exc

        self.settings.whisper_download_root.mkdir(parents=True, exist_ok=True)
        logger.info(
            "Loading offline ASR model %s on CPU (%s). First launch may download the model.",
            self.settings.whisper_model,
            self.settings.whisper_compute_type,
        )
        self._model = WhisperModel(
            self.settings.whisper_model,
            device="cpu",
            compute_type=self.settings.whisper_compute_type,
            cpu_threads=self.settings.whisper_cpu_threads,
            num_workers=1,
            download_root=str(Path(self.settings.whisper_download_root)),
        )
        logger.info("Speech model is ready.")

    def transcribe(self, pcm16_audio: bytes, sample_rate: int) -> Transcription:
        """Transcribe one complete utterance with a command-domain prompt."""
        if self._model is None:
            self.load()
        if sample_rate != 16000:
            raise ValueError("Faster-Whisper engine expects 16 kHz audio.")
        if not pcm16_audio:
            return Transcription(text="")

        audio = np.frombuffer(pcm16_audio, dtype=np.int16).astype(np.float32) / 32768.0
        prompt = (
            "Transcribe the spoken English computer command. Product and application names: "
            "IVRA, Notepad, Calculator, Paint, File Explorer. Common actions: click, "
            "double click, right click, scroll, press enter, press escape, copy, paste, save."
        )
        segments, info = self._model.transcribe(
            audio,
            language="en",
            task="transcribe",
            beam_size=self.settings.whisper_beam_size,
            temperature=0.0,
            condition_on_previous_text=False,
            initial_prompt=prompt,
            vad_filter=True,
            vad_parameters={"min_silence_duration_ms": 250},
            no_speech_threshold=0.6,
            log_prob_threshold=-1.0,
            compression_ratio_threshold=2.4,
        )
        # faster-whisper returns a generator; materialize it to finish inference.
        completed_segments = list(segments)
        if not completed_segments:
            return Transcription(
                text="",
                language=getattr(info, "language", "en"),
                language_probability=getattr(info, "language_probability", None),
            )

        text = " ".join(segment.text.strip() for segment in completed_segments).strip()
        probabilities = [float(segment.no_speech_prob) for segment in completed_segments]
        no_speech_probability = sum(probabilities) / len(probabilities) if probabilities else None
        if no_speech_probability is not None and no_speech_probability > 0.75:
            text = ""

        return Transcription(
            text=text,
            language=getattr(info, "language", "en"),
            language_probability=getattr(info, "language_probability", None),
            no_speech_probability=no_speech_probability,
        )
