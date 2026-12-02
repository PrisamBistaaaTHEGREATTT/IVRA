"""A dedicated text-to-speech worker to keep the GUI and audio thread responsive."""

from __future__ import annotations

import logging
import queue
import threading

logger = logging.getLogger(__name__)


class VoiceFeedback:
    """Queue spoken responses and keep one pyttsx3 engine on its owning thread."""

    def __init__(self, rate: int = 175) -> None:
        self._rate = rate
        self._queue: queue.Queue[str | None] = queue.Queue(maxsize=32)
        self._thread = threading.Thread(target=self._run, name="ivra-tts", daemon=True)
        self._thread.start()

    def speak(self, text: str) -> None:
        """Queue a short response without blocking the caller."""
        if not text:
            return
        try:
            self._queue.put_nowait(text)
        except queue.Full:
            logger.warning("TTS queue is full; dropping a spoken status message.")

    def close(self) -> None:
        """Ask the speech worker to exit."""
        try:
            self._queue.put_nowait(None)
        except queue.Full:
            logger.warning("Could not enqueue TTS shutdown marker because the queue is full.")

    def _run(self) -> None:
        engine = None
        try:
            import pyttsx3

            engine = pyttsx3.init()
            engine.setProperty("rate", self._rate)
            while True:
                message = self._queue.get()
                if message is None:
                    break
                engine.say(message)
                engine.runAndWait()
        except Exception:
            logger.exception("Text-to-speech initialization or playback failed.")
        finally:
            if engine is not None:
                try:
                    engine.stop()
                except Exception:
                    logger.debug("TTS engine shutdown failed.", exc_info=True)
