"""Silence-based speech segmentation for 16 kHz mono PCM16 audio."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True, slots=True)
class SegmenterConfig:
    """Tunable endpoint-detection settings."""

    sample_rate: int = 16000
    block_size: int = 1024
    min_speech_rms: float = 450.0
    noise_multiplier: float = 2.5
    silence_ms: int = 850
    min_utterance_ms: int = 250
    max_utterance_seconds: float = 8.0
    pre_roll_ms: int = 250


class AudioSegmenter:
    """Convert continuous PCM16 microphone blocks into complete speech utterances.

    This intentionally uses a small energy-based endpoint detector rather than adding
    another mandatory VAD dependency. Its thresholds are configurable for different
    microphones and rooms.
    """

    def __init__(self, config: SegmenterConfig) -> None:
        self.config = config
        block_ms = 1000.0 * config.block_size / config.sample_rate
        self._pre_roll_blocks = max(1, round(config.pre_roll_ms / block_ms))
        self._silence_blocks_required = max(1, round(config.silence_ms / block_ms))
        self._min_blocks = max(1, round(config.min_utterance_ms / block_ms))
        self._max_blocks = max(1, round(config.max_utterance_seconds / (block_ms / 1000.0)))
        self._pre_roll: deque[bytes] = deque(maxlen=self._pre_roll_blocks)
        self._speech_blocks: list[bytes] = []
        self._silence_blocks = 0
        self._noise_floor = 100.0
        self._in_speech = False

    def feed(self, pcm16_block: bytes) -> bytes | None:
        """Consume one PCM16 block and return an utterance when its endpoint is detected."""
        if not pcm16_block:
            return None
        samples = np.frombuffer(pcm16_block, dtype=np.int16)
        if samples.size == 0:
            return None

        rms = float(np.sqrt(np.mean(samples.astype(np.float32) ** 2)))
        threshold = max(self.config.min_speech_rms, self._noise_floor * self.config.noise_multiplier)

        if not self._in_speech:
            if rms >= threshold:
                self._in_speech = True
                self._speech_blocks = [*self._pre_roll, pcm16_block]
                self._silence_blocks = 0
                self._pre_roll.clear()
            else:
                # Slowly learn the room's quiet background level without following speech.
                self._noise_floor = (0.97 * self._noise_floor) + (0.03 * rms)
                self._pre_roll.append(pcm16_block)
                return None
        else:
            self._speech_blocks.append(pcm16_block)
            if rms < threshold:
                self._silence_blocks += 1
            else:
                self._silence_blocks = 0

        if (
            self._silence_blocks >= self._silence_blocks_required
            or len(self._speech_blocks) >= self._max_blocks
        ):
            utterance = b"".join(self._speech_blocks)
            block_count = len(self._speech_blocks)
            self.reset()
            if block_count >= self._min_blocks:
                return utterance
        return None

    def reset(self) -> None:
        """Discard the current utterance and restore the idle state."""
        self._pre_roll.clear()
        self._speech_blocks.clear()
        self._silence_blocks = 0
        self._in_speech = False

    @property
    def is_speaking(self) -> bool:
        """Whether the segmenter is currently collecting a speech utterance."""
        return self._in_speech
