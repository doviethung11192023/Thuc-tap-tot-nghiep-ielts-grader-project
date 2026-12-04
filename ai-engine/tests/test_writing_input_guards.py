"""Tests for Writing guardrails: non-English cap, repetition cap, prompt copy deduction, Task 1 factual cap."""
from types import SimpleNamespace
import pytest

import services.writing.grading_pipeline as gp
import services.writing.task2_reference_pipeline as t2p
from schemas.llm_output import AgentCriterionOutput, AllAgentOutputs
from services.writing.key_point_checker import KeyPointCheck, KeyPointItem
from services.writing.task_type_classifier import TaskTypeResult
from services.writing.writing_input_guards import analyze_writing_input, apply_writing_caps
from utils.preprocessor import count_words


def _outputs(ta=7.0, cc=8.0, lr=7.0, gra=7.0):
    return AllAgentOutputs(
        ta=AgentCriterionOutput(band=ta, summary="ta"),
        cc=AgentCriterionOutput(band=cc, summary="cc"),
        lr=AgentCriterionOutput(band=lr, summary="lr"),
        gra=AgentCriterionOutput(band=gra, summary="gra"),
    )


def test_non_english_vietnamese_and_emoji_caps_all_criteria_at_1_0():
    essay = (
        "Theo tôi học đại học nên miễn phí cho tất cả sinh viên 🎓🔥 "
        "vì điều này giúp gia đình nghèo có cơ hội phát triển tương lai tốt đẹp hơn 📚✨."
    )
    guard = analyze_writing_input("Education should be free for everyone.", essay, count_words)
    assert guard.overall_cap == 1.0
    assert "non_english_content" in guard.warnings
    outs = _outputs(ta=4.0, cc=5.0, lr=4.0, gra=4.0)
    apply_writing_caps(outs, guard)
    assert (outs.ta.band, outs.cc.band, outs.lr.band, outs.gra.band) == (1.0, 1.0, 1.0, 1.0)
    assert outs.overall_band == 1.0


def test_english_essay_with_vietnamese_proper_nouns_not_penalized():
    essay = (
        "Public transport in major cities such as Hà Nội and Đà Nẵng has developed rapidly over the last decade. "
        "Although traffic congestion remains a challenge during peak hours, metro investments offer cleaner mobility "
        "options for commuters and students across urban districts while reducing air pollution significantly."
    )
    guard = analyze_writing_input("Urban transport development.", essay, count_words)
    assert guard.overall_cap is None
    assert "non_english_content" not in guard.warnings


def test_excessive_sentence_repetition_caps_cc_lr_gra():
    para = "Governments should invest more money in renewable energy infrastructure immediately. "
    essay = " ".join([para.strip()] * 6)
    guard = analyze_writing_input("Energy investment.", essay, count_words)
    assert "excessive_repetition" in guard.warnings
    outs = _outputs(ta=5.0, cc=7.0, lr=5.0, gra=6.0)
    apply_writing_caps(outs, guard)
    assert outs.cc.band <= 3.0
    assert outs.lr.band <= 4.0
    assert outs.gra.band <= 4.0
    assert outs.ta.band == 5.0


def test_prompt_copy_deduction_reduces_effective_word_count():
    title = "Some people believe governments should fund public libraries instead of sports facilities."
    essay = (
        f"{title} {title} "
        "In my opinion, balanced funding is necessary because both intellectual growth and physical health "
        "matter for local communities across all age groups today."
    )
    guard = analyze_writing_input(title, essay, count_words)
    assert guard.copied_prompt_words == count_words(title) * 2
    assert guard.effective_word_count == count_words(essay) - count_words(title) * 2
    assert 20 <= guard.effective_word_count <= 30


def test_task1_inverted_key_points_caps_ta_at_4_0():
    key_check = KeyPointCheck(items=[
        KeyPointItem(id="f1", statement="Butter rose", covered=True, accurate=False),
        KeyPointItem(id="f2", statement="Margarine note", covered=True, accurate=None),
        KeyPointItem(id="f3", statement="Low fat rose", covered=True, accurate=False),
    ])
    assert key_check.verified_accurate == 0
    assert key_check.wrong_count == 2
    guard = analyze_writing_input("Chart", "Clean English report about butter and margarine trends.", count_words)
    outs = _outputs(ta=5.5, cc=9.0, lr=7.0, gra=7.0)
    warnings = apply_writing_caps(outs, guard, key_check)
    assert "task1_inaccurate_key_points" in warnings
    assert outs.ta.band == 4.0


@pytest.mark.asyncio
async def test_task2_reference_pipeline_does_not_bypass_guards(monkeypatch):
    async def fake_grade(_compiled):
        return _outputs(ta=4.0, cc=5.0, lr=4.0, gra=4.0)

    class FakeSynthesis:
        def __init__(self, prompt_manager=None):
            pass

        async def synthesize_and_rewrite(self, **_kwargs):
            return {"scores": {"overall_band": _kwargs["all_agent_outputs"].overall_band}}

    monkeypatch.setattr(t2p, "classify_task_type", lambda _t: SimpleNamespace(task_type="opinion", classifier="stub"))
    monkeypatch.setattr(t2p, "compute_lexical", lambda _p: object())
    monkeypatch.setattr(t2p, "select_ladder", lambda _tt, _e: SimpleNamespace(references=(), gaps=()))
    monkeypatch.setattr(t2p, "build_grade_prompt", lambda *_a: SimpleNamespace(model="m", langfuse_prompt=SimpleNamespace(version=1)))
    monkeypatch.setattr(t2p, "get_prompt_manager", lambda: None)
    monkeypatch.setattr(t2p, "grade_all_criteria", fake_grade)
    monkeypatch.setattr(t2p, "SynthesisService", FakeSynthesis)

    vietnamese = " ".join(["Học đại học nên miễn phí cho sinh viên nghèo 🎓"] * 4)
    res = await gp.run_grading_pipeline("Free college", vietnamese, task_type="task2")
    assert res["scores"]["overall_band"] == 1.0
    assert "non_english_content" in res["guard_warnings"]
