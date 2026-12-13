"""A Speaking test too short to grade gets a band fixed in code and never reaches the LLM."""
import pytest

from services.speaking import speaking_grading_pipeline as pipeline
from services.speaking.speaking_coverage_cap import UnansweredQuestion
from services.speaking.speaking_length_shortcut import measure_short_test
from tests.test_speaking_pipeline import _run, _silent, _spoken, stubs  # noqa: F401  (fixture)


@pytest.mark.parametrize("words, questions, band", [
    (0, 0, None), (0, 4, 1.0), (11, 4, 1.0), (12, 4, 2.0), (31, 4, 2.0), (32, 4, None), (500, 12, None),
])
def test_tiers_by_words_per_question(words, questions, band):
    short = measure_short_test(words, questions)
    assert (None if short is None else short.band) == band


@pytest.fixture
def real_shortcut(stubs, monkeypatch):
    monkeypatch.setattr(pipeline, "measure_short_test", measure_short_test)
    return stubs


def test_short_test_skips_every_llm_call(real_shortcut, monkeypatch):
    # "um I like music": 3 words without the filler, twice, over 2 questions → 3.0 a question → 2.0
    result = _run(monkeypatch, [_spoken("r1", 1), _spoken("r2", 2)])
    assert real_shortcut["criteria"] == {} and real_shortcut["overall"] == 0
    assert {name: c["band"] for name, c in result["criteria"].items()} == {"fc": 2.0, "lr": 2.0, "gra": 2.0, "pr": 2.0}
    assert result["pipeline"] == "length_rule" and result["model"] is None and result["no_speech"] is False
    assert result["short_test"]["words_per_question"] == 3.0
    assert [row["response_id"] for row in result["responses"]] == ["r1", "r2"]
    assert result["overall"]["overall_summary"].startswith("Cả bài chỉ nói 6 từ cho 2 câu hỏi")


def test_skipped_and_silent_questions_count_in_the_average(real_shortcut, monkeypatch):
    unanswered = [UnansweredQuestion(3, "Why?")]
    result = _run(monkeypatch, [_spoken("r1", 1), _silent("r2", 2)], unanswered)
    assert result["short_test"] == {**result["short_test"], "word_count": 3, "question_count": 3}
    assert result["criteria"]["fc"]["band"] == 1.0
