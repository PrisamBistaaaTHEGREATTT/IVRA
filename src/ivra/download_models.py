"""Download/cache the configured Faster-Whisper model before first use."""

from __future__ import annotations

import sys

from ivra.config import Settings


def main() -> int:
    settings = Settings.from_env()
    if settings.asr_backend != "faster-whisper":
        print("The selected backend is not Faster-Whisper; no Whisper model download needed.")
        return 0
    try:
        from ivra.speech.faster_whisper_engine import FasterWhisperEngine

        print(
            f"Preparing {settings.whisper_model} (CPU/{settings.whisper_compute_type}). "
            "The first download can be several hundred MB."
        )
        FasterWhisperEngine(settings).load()
        print("Speech model is ready for offline use.")
        return 0
    except Exception as exc:
        print(f"Model preparation failed: {exc}")
        print("You can retry later by running: python -m ivra.download_models")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
