"""BR-30: LR and GRA ceiling when Whisper's own word confidence is low (it guessed or repaired words)."""
import pytest

from services.speaking.speaking_transcript_trust_cap import measure_transcript_trust


@pytest.mark.parametrize("confidence, ceiling", [
    (0.95, None), (0.85, None), (0.849, 6.0), (0.80, 6.0), (0.799, 5.0), (0.5, 5.0), (0.0, 5.0),
])
def test_ceiling_follows_word_confidence(confidence, ceiling):
    assert measure_transcript_trust(confidence, 100).language_max == ceiling


@pytest.mark.parametrize("words, ceiling", [(29, None), (30, 5.0), (0, None)])
def test_needs_thirty_words(words, ceiling):
    assert measure_transcript_trust(0.7, words).language_max == ceiling


def test_note_names_the_confidence_and_criteria():
    trust = measure_transcript_trust(0.7234, 120)
    assert trust.mean_word_confidence == 0.723
    assert "72%" in trust.note() and "LR và GRA tối đa 5.0" in trust.note()
    assert trust.as_dict() == {"mean_word_confidence": 0.723, "word_count": 120, "language_max": 5.0,
                               "note": trust.note()}
    assert measure_transcript_trust(0.9, 120).as_dict()["note"] is None
