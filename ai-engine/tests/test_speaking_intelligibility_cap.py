"""BR-24: a clean recording that matches its transcript badly caps every criterion; a bad recording does not."""
import pytest

from services.speaking.audio_signal import AudioQuality
from services.speaking.phoneme_comparison import ComparisonSummary
from services.speaking.speaking_intelligibility_cap import measure_intelligibility

CLEAN = AudioQuality(60.0, 50.0, -20.0, 0.0, 14.0)


def _comparison(accuracy, clear, words=300):
    return ComparisonSummary(accuracy, clear, 0.0, 0, 0, words)


@pytest.mark.parametrize("accuracy, clear, ceiling", [
    (0.91, 0.97, None),     # 2026-11-12 12:09, fluent speech
    (0.88, 0.92, None),     # 2026-11-12 12:17
    (0.57, 0.46, 5.0),      # 2026-11-12 22:17, learner's own estimate band 2–3
    (0.45, 0.31, 4.0),      # recording played through a loudspeaker
    (0.03, 0.0, 4.0),       # 13:05, "what, what, what"
    (0.80, 0.78, None),     # typical band 8 mock test, capped at 6.0 before 2026-12-22
    (0.65, 0.45, None),     # few clear words alone is not enough
    (0.58, 0.90, None),     # low accuracy alone is not enough
    (0.50, 0.34, 5.0),      # on the accuracy limit: only the milder ceiling
    (0.60, 0.49, None),
])
def test_ceiling_follows_how_well_the_audio_supports_the_transcript(accuracy, clear, ceiling):
    assert measure_intelligibility(_comparison(accuracy, clear), CLEAN).max_band == ceiling


def test_note_tells_the_learner_why():
    note = measure_intelligibility(_comparison(0.57, 0.46), CLEAN).note()
    assert "46% từ được nghe rõ" in note and "5.0" in note


@pytest.mark.parametrize("quality, accuracy, clear, words, expected_cap, expected_warning", [
    (AudioQuality(60.0, 50.0, -20.0, 0.0, 5.0), 0.72, 0.80, 300, None, "low_audio_quality"),
    (AudioQuality(60.0, 50.0, -20.0, 0.05, 30.0), 0.72, 0.80, 300, None, "low_audio_quality"),
    (AudioQuality(60.0, 50.0, -20.0, 0.0, 5.0), 0.30, 0.20, 300, 6.0, "low_audio_quality"),
    (AudioQuality(60.0, 50.0, -20.0, 0.05, 30.0), 0.30, 0.20, 300, 6.0, "low_audio_quality"),
    (CLEAN, 0.30, 0.20, 10, None, None),
])
def test_bad_or_thin_recording_ceiling_and_warning(quality, accuracy, clear, words, expected_cap, expected_warning):
    result = measure_intelligibility(_comparison(accuracy, clear, words), quality)
    assert result.max_band == expected_cap
    assert result.audio_quality_warning == expected_warning
    if expected_warning:
        assert result.note() is not None
