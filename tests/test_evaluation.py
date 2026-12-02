from ivra.evaluation import word_error_rate


def test_wer_for_exact_match_is_zero() -> None:
    assert word_error_rate("Open Notepad", "open notepad") == 0.0


def test_wer_counts_word_substitutions() -> None:
    assert word_error_rate("open notepad", "open calculator") == 0.5


def test_wer_handles_empty_reference() -> None:
    assert word_error_rate("", "") == 0.0
    assert word_error_rate("", "hello") == 1.0
