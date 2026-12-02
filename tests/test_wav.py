import wave

import numpy as np
import pytest

from ivra.audio.wav import load_pcm16_wav


def test_load_pcm16_wav(tmp_path) -> None:
    path = tmp_path / "sample.wav"
    pcm = np.zeros(1600, dtype=np.int16).tobytes()
    with wave.open(str(path), "wb") as wav_file:
        wav_file.setnchannels(1)
        wav_file.setsampwidth(2)
        wav_file.setframerate(16000)
        wav_file.writeframes(pcm)
    assert load_pcm16_wav(path) == pcm


def test_rejects_incompatible_sample_rate(tmp_path) -> None:
    path = tmp_path / "wrong_rate.wav"
    with wave.open(str(path), "wb") as wav_file:
        wav_file.setnchannels(1)
        wav_file.setsampwidth(2)
        wav_file.setframerate(44100)
        wav_file.writeframes(np.zeros(100, dtype=np.int16).tobytes())
    with pytest.raises(ValueError, match="expected 16000 Hz"):
        load_pcm16_wav(path)
