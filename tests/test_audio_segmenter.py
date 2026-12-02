import numpy as np

from ivra.audio.segmenter import AudioSegmenter, SegmenterConfig


def _block(amplitude: int, size: int = 1024) -> bytes:
    values = np.full(size, amplitude, dtype=np.int16)
    return values.tobytes()


def test_segmenter_returns_utterance_after_configured_silence() -> None:
    segmenter = AudioSegmenter(
        SegmenterConfig(
            sample_rate=16000,
            block_size=1024,
            min_speech_rms=500,
            noise_multiplier=2.5,
            silence_ms=120,
            min_utterance_ms=100,
            max_utterance_seconds=4,
            pre_roll_ms=0,
        )
    )

    assert segmenter.feed(_block(0)) is None
    assert segmenter.feed(_block(3000)) is None
    assert segmenter.feed(_block(3000)) is None
    assert segmenter.is_speaking
    assert segmenter.feed(_block(0)) is None
    utterance = segmenter.feed(_block(0))

    assert utterance is not None
    # The utterance includes one pre-roll block, two speech blocks, and two silence blocks.
    assert len(utterance) == 5 * 1024 * 2
    assert not segmenter.is_speaking


def test_segmenter_discards_too_short_noise() -> None:
    segmenter = AudioSegmenter(
        SegmenterConfig(
            sample_rate=16000,
            block_size=1024,
            min_speech_rms=500,
            noise_multiplier=2.5,
            silence_ms=64,
            min_utterance_ms=250,
            max_utterance_seconds=4,
            pre_roll_ms=0,
        )
    )
    segmenter.feed(_block(3000))
    result = segmenter.feed(_block(0))
    assert result is None
    assert not segmenter.is_speaking
