"""Centralized configuration loaded from environment variables and an optional .env file."""

from __future__ import annotations

import math
import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(PROJECT_ROOT / ".env", override=False)


def _env_int(name: str, default: int) -> int:
    value = os.getenv(name)
    if value is None or not value.strip():
        return default
    try:
        return int(value)
    except ValueError as exc:
        raise ValueError(f"{name} must be an integer; got {value!r}.") from exc


def _env_float(name: str, default: float) -> float:
    value = os.getenv(name)
    if value is None or not value.strip():
        return default
    try:
        return float(value)
    except ValueError as exc:
        raise ValueError(f"{name} must be a number; got {value!r}.") from exc


def _env_bool(name: str, default: bool) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    normalized = value.strip().lower()
    if normalized in {"1", "true", "yes", "on"}:
        return True
    if normalized in {"0", "false", "no", "off"}:
        return False
    raise ValueError(f"{name} must be true or false; got {value!r}.")


def _project_path(value: str) -> Path:
    path = Path(value).expanduser()
    return path if path.is_absolute() else PROJECT_ROOT / path


@dataclass(frozen=True, slots=True)
class Settings:
    """Immutable runtime settings for speech, audio, logging, and model storage."""

    asr_backend: str
    whisper_model: str
    whisper_compute_type: str
    whisper_cpu_threads: int
    whisper_beam_size: int
    whisper_download_root: Path
    vosk_model_dir: Path
    sample_rate: int
    audio_block_size: int
    audio_device: str | int | None
    audio_queue_blocks: int
    min_speech_rms: float
    noise_multiplier: float
    silence_ms: int
    min_utterance_ms: int
    max_utterance_seconds: float
    pre_roll_ms: int
    log_level: str
    log_transcripts: bool

    @classmethod
    def from_env(cls) -> "Settings":
        """Build settings and reject invalid values early."""
        backend = os.getenv("IVRA_ASR_BACKEND", "faster-whisper").strip().lower()
        if backend not in {"faster-whisper", "vosk"}:
            raise ValueError("IVRA_ASR_BACKEND must be 'faster-whisper' or 'vosk'.")

        device_text = os.getenv("IVRA_AUDIO_DEVICE", "").strip()
        audio_device: str | int | None = None
        if device_text:
            audio_device = int(device_text) if device_text.isdigit() else device_text

        settings = cls(
            asr_backend=backend,
            whisper_model=os.getenv("IVRA_WHISPER_MODEL", "small.en").strip(),
            whisper_compute_type=os.getenv("IVRA_WHISPER_COMPUTE_TYPE", "int8").strip(),
            whisper_cpu_threads=_env_int("IVRA_WHISPER_CPU_THREADS", 6),
            whisper_beam_size=_env_int("IVRA_WHISPER_BEAM_SIZE", 5),
            whisper_download_root=PROJECT_ROOT / "models" / "faster-whisper",
            vosk_model_dir=_project_path(
                os.getenv("IVRA_VOSK_MODEL_DIR", "models/vosk-model-small-en-us-0.15")
            ),
            sample_rate=_env_int("IVRA_SAMPLE_RATE", 16000),
            audio_block_size=_env_int("IVRA_AUDIO_BLOCK_SIZE", 1024),
            audio_device=audio_device,
            audio_queue_blocks=_env_int("IVRA_AUDIO_QUEUE_BLOCKS", 128),
            min_speech_rms=_env_float("IVRA_MIN_SPEECH_RMS", 450.0),
            noise_multiplier=_env_float("IVRA_NOISE_MULTIPLIER", 2.5),
            silence_ms=_env_int("IVRA_SILENCE_MS", 850),
            min_utterance_ms=_env_int("IVRA_MIN_UTTERANCE_MS", 250),
            max_utterance_seconds=_env_float("IVRA_MAX_UTTERANCE_SECONDS", 15.0),
            pre_roll_ms=_env_int("IVRA_PRE_ROLL_MS", 250),
            log_level=os.getenv("IVRA_LOG_LEVEL", "INFO").strip().upper(),
            log_transcripts=_env_bool("IVRA_LOG_TRANSCRIPTS", False),
        )
        settings.validate()
        return settings

    def validate(self) -> None:
        """Validate values that could otherwise cause silent audio or runtime failures."""
        if self.sample_rate != 16000:
            raise ValueError("IVRA_SAMPLE_RATE must be 16000 for the configured ASR engines.")
        if not self.whisper_model or not self.whisper_compute_type:
            raise ValueError("Whisper model and compute type cannot be empty.")
        if self.log_level not in {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}:
            raise ValueError("IVRA_LOG_LEVEL must be DEBUG, INFO, WARNING, ERROR, or CRITICAL.")
        if self.audio_block_size < 256:
            raise ValueError("IVRA_AUDIO_BLOCK_SIZE must be at least 256.")
        if self.audio_queue_blocks < 4:
            raise ValueError("IVRA_AUDIO_QUEUE_BLOCKS must be at least 4.")
        if self.whisper_cpu_threads < 1 or self.whisper_beam_size < 1:
            raise ValueError("Whisper CPU threads and beam size must be positive integers.")
        if (
            not math.isfinite(self.min_speech_rms)
            or not math.isfinite(self.noise_multiplier)
            or self.min_speech_rms <= 0
            or self.noise_multiplier <= 1
        ):
            raise ValueError("Speech RMS must be finite and positive; noise multiplier must exceed 1.")
        if not math.isfinite(self.max_utterance_seconds):
            raise ValueError("IVRA_MAX_UTTERANCE_SECONDS must be finite.")
        if self.silence_ms < 200 or self.min_utterance_ms < 100:
            raise ValueError("Silence and minimum utterance durations are too short.")
        if self.max_utterance_seconds < 1 or self.pre_roll_ms < 0:
            raise ValueError("Maximum utterance duration and pre-roll settings are invalid.")
