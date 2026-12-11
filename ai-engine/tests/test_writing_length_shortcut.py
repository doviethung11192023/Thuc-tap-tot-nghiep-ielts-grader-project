"""An essay too short to grade gets a band fixed in code and never reaches the LLM."""
import pytest

import services.writing.grading_pipeline as gp
from services.writing.writing_input_guards import analyze_writing_input
from services.writing.writing_length_shortcut import short_essay_result
from utils.preprocessor import count_words

PROMPT = "Some people think that university education should be free for every student. Discuss both views."


def words(n: int) -> str:
    return " ".join(["students"] * (n - 1) + ["learn."])


def shortcut(task, essay, title=PROMPT):
    return short_essay_result(task, essay, analyze_writing_input(title, essay, count_words))


@pytest.mark.parametrize("task, n, band", [
    ("task2", 1, 1.0), ("task2", 20, 1.0), ("task2", 21, 2.0), ("task2", 49, 2.0), ("task2", 50, None),
    ("task1", 20, 1.0), ("task1", 21, 2.0), ("task1", 29, 2.0), ("task1", 30, None),
])
def test_flat_band_tiers(task, n, band):
    result = shortcut(task, words(n))
    assert (None if result is None else result["scores"]["overall_band"]) == band


def test_result_has_the_keys_core_reads():
    result = shortcut("task2", words(30))
    assert result["scores"] == {"overall_band": 2.0, "task_response": 2.0, "coherence_cohesion": 2.0,
                                "lexical_resource": 2.0, "grammatical_range_and_accuracy": 2.0}
    feedback = result["criteria_analysis"]["task_response"]["feedback"]
    assert feedback["areas_to_improve"][0] == "Bài chỉ có 30/250 từ, quá ngắn để thể hiện năng lực nên mọi tiêu chí là 2.0."
    assert result["inline_annotations"] == [] and result["overall_upgraded_essay"] == words(30)
    assert result["pipeline"] == "length_rule" and result["model"] is None
    assert {c["rule"] for c in result["ceilings"]} == {"very_short"}


def test_copied_prompt_does_not_count():
    """Pasting the question twice plus a few words is still too short."""
    essay = f"{PROMPT} {PROMPT} I agree with this."
    assert count_words(essay) > 30
    assert shortcut("task2", essay)["scores"]["overall_band"] == 1.0


@pytest.mark.asyncio
@pytest.mark.parametrize("task", ["task1", "task2"])
async def test_pipeline_makes_no_llm_call(task, monkeypatch):
    async def must_not_run(*args, **kwargs):
        raise AssertionError("LLM step called for a too-short essay")

    monkeypatch.setattr(gp, "run_task2_reference_pipeline", must_not_run)
    monkeypatch.setattr(gp, "describe_chart", must_not_run)
    monkeypatch.setattr(gp, "evaluate_all_criteria", must_not_run)
    result = await gp.run_grading_pipeline(PROMPT, "I think yes.", task, "https://r2/x.png")
    assert result["scores"]["overall_band"] == 1.0 and result["task_type"] == task
