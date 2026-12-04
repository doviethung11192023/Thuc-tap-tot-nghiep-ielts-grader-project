"""BR-29: FC ceiling from audio pauses and speech runs; transcript disfluency only makes it stricter."""
import pytest

from services.speaking.speaking_fluency_cap import measure_fluency


def _metrics(pause=0.10, run=15.0, words=200, minutes=2.0, fillers=0, repetitions=0, corrections=0):
    return {"pause_ratio": pause, "mean_run_syllables": run, "word_count": words, "speaking_minutes": minutes,
            "filler_count": fillers, "repetition_count": repetitions, "self_correction_count": corrections}


@pytest.mark.parametrize("pause, run, ceiling", [
    (0.08, 22.0, None), (0.12, 11.0, None), (0.10, 15.0, None),    # 2026-11-30 fluent tests
    (0.183, 9.19, 6.0),                                             # weak test
    (0.52, 3.5, 4.0),                                               # broken test
    (0.40, 15.0, 4.0), (0.399, 15.0, 5.0), (0.10, 4.99, 4.0), (0.10, 5.0, 5.0),
    (0.25, 15.0, 5.0), (0.249, 15.0, 6.0), (0.10, 7.99, 5.0), (0.10, 8.0, 6.0),
    (0.18, 15.0, 6.0), (0.179, 15.0, None), (0.10, 9.99, 6.0), (0.10, 10.0, None),
])
def test_audio_tiers(pause, run, ceiling):
    limits = measure_fluency(_metrics(pause, run))
    assert limits.audio_max == ceiling and limits.fc_max == ceiling


@pytest.mark.parametrize("disfluent, ceiling", [
    (10, None), (11, 6.0), (16, 6.0), (17, 5.0), (30, 5.0), (31, 4.0),     # per 200 words: >5, >8, >15 per 100
])
def test_transcript_disfluency_tiers(disfluent, ceiling):
    limits = measure_fluency(_metrics(fillers=disfluent))
    assert limits.disfluency_max == ceiling and limits.fc_max == ceiling


def test_every_disfluency_kind_counts():
    assert measure_fluency(_metrics(fillers=4, repetitions=4, corrections=4)).disfluency_per_100_words == 6.0


def test_disfluency_only_makes_the_ceiling_stricter():
    stricter = measure_fluency(_metrics(pause=0.20, run=15.0, fillers=40))      # audio 6.0, transcript 4.0
    assert (stricter.audio_max, stricter.disfluency_max, stricter.fc_max) == (6.0, 4.0, 4.0)
    looser = measure_fluency(_metrics(pause=0.45, run=15.0, fillers=12))        # audio 4.0, transcript 6.0
    assert looser.fc_max == 4.0


@pytest.mark.parametrize("minutes, words", [(0.99, 200), (2.0, 49), (0.5, 30)])
def test_sample_too_short_gets_no_ceiling(minutes, words):
    limits = measure_fluency(_metrics(pause=0.52, run=3.5, words=words, minutes=minutes, fillers=40))
    assert limits.fc_max is None and limits.audio_max is None and limits.note() is None


def test_minimum_sample_is_inclusive():
    assert measure_fluency(_metrics(pause=0.52, words=50, minutes=1.0)).fc_max == 4.0


def test_missing_keys_ignore_that_signal():
    assert measure_fluency({}).fc_max is None
    no_pause = {"mean_run_syllables": 6.0, "word_count": 100, "speaking_minutes": 1.5}
    limits = measure_fluency(no_pause)
    assert limits.fc_max == 5.0 and limits.disfluency_per_100_words is None
    assert "6.0 âm tiết" in limits.note() and "%" not in limits.note()
    only_pause = {"pause_ratio": 0.30, "word_count": 100, "speaking_minutes": 1.5, "filler_count": 9}
    assert measure_fluency(only_pause).fc_max == 5.0       # audio 5.0; 9 per 100 words also 5.0


def test_note_names_the_measured_numbers():
    note = measure_fluency(_metrics(pause=0.52, run=3.5)).note()
    assert "52%" in note and "3.5 âm tiết" in note and "FC tối đa 4.0" in note
    note = measure_fluency(_metrics(fillers=40)).note()
    assert "20.0 lần ngập ngừng" in note and "FC tối đa 4.0" in note and "%" not in note
    assert measure_fluency(_metrics()).as_dict()["note"] is None
