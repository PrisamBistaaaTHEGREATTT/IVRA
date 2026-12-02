import pytest

from ivra.config import Settings


def test_settings_defaults_to_faster_whisper(monkeypatch) -> None:
    monkeypatch.delenv("IVRA_ASR_BACKEND", raising=False)
    settings = Settings.from_env()
    assert settings.asr_backend == "faster-whisper"
    assert settings.whisper_model == "small.en"
    assert settings.whisper_compute_type == "int8"
    assert settings.sample_rate == 16000


def test_rejects_unsupported_backend(monkeypatch) -> None:
    monkeypatch.setenv("IVRA_ASR_BACKEND", "cloud")
    with pytest.raises(ValueError, match="IVRA_ASR_BACKEND"):
        Settings.from_env()


def test_rejects_unsupported_sample_rate(monkeypatch) -> None:
    monkeypatch.setenv("IVRA_SAMPLE_RATE", "44100")
    with pytest.raises(ValueError, match="must be 16000"):
        Settings.from_env()
