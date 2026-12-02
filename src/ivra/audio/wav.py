"""Small WAV helpers used by notebook evaluation."""

from __future__ import annotations

import wave
from pathlib import Path


def load_pcm16_wav(path: str | Path, expected_sample_rate: int = 16000) -> bytes:
    """Load mono, 16-bit PCM WAV data without adding an audio-decoding dependency."""
    wav_path = Path(path)
    if not wav_path.is_file():
        raise FileNotFoundError(f"Audio sample not found: {wav_path}")

    with wave.open(str(wav_path), "rb") as wav_file:
        channels = wav_file.getnchannels()
        sample_width = wav_file.getsampwidth()
        sample_rate = wav_file.getframerate()
        if channels != 1 or sample_width != 2:
            raise ValueError(f"{wav_path} must be mono, 16-bit PCM WAV.")
        if sample_rate != expected_sample_rate:
            raise ValueError(
                f"{wav_path} is {sample_rate} Hz; expected {expected_sample_rate} Hz. "
                "Resample it to 16 kHz mono PCM16 before benchmarking."
            )
        return wav_file.readframes(wav_file.getnframes())
