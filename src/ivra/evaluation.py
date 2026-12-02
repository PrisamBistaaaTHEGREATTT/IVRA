"""Small dependency-free helpers for measuring transcription quality."""

from __future__ import annotations

import re
import string


def _words(text: str) -> list[str]:
    translation = str.maketrans("", "", string.punctuation)
    normalized = (text or "").lower().translate(translation)
    return re.sub(r"\s+", " ", normalized).strip().split()


def word_error_rate(reference: str, hypothesis: str) -> float:
    """Calculate word error rate (substitutions + deletions + insertions) / reference.

    A blank reference is treated as 0 only when the hypothesis is also blank; otherwise
    it returns 1.0 so empty-reference rows do not cause division-by-zero failures.
    """
    reference_words = _words(reference)
    hypothesis_words = _words(hypothesis)
    if not reference_words:
        return 0.0 if not hypothesis_words else 1.0

    previous = list(range(len(hypothesis_words) + 1))
    for row_index, reference_word in enumerate(reference_words, start=1):
        current = [row_index]
        for column_index, hypothesis_word in enumerate(hypothesis_words, start=1):
            substitution_cost = 0 if reference_word == hypothesis_word else 1
            current.append(
                min(
                    current[column_index - 1] + 1,
                    previous[column_index] + 1,
                    previous[column_index - 1] + substitution_cost,
                )
            )
        previous = current
    return previous[-1] / len(reference_words)
