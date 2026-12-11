"""
Writing too short to grade: the band is decided in code and no LLM is called (set 2026-12-09).

≤ 20 words gets 1.0 and under 20% of the minimum gets 2.0 on every criterion
(`flat_length_ceilings`). Grading such an essay with the LLM costs a full run (classifier,
grading, rewrite) only for the code ceilings to overwrite the bands afterwards, so the result
is built here instead, with the same keys the synthesis step returns. The count excludes words
copied from the prompt, so pasting the question does not escape the rule.
"""
from __future__ import annotations

from services.langfuse.prompt_manager import WritingTask
from services.llm.prompt_builder import MIN_WORDS
from services.writing.writing_band_ceilings import WritingCeilings, flat_length_ceilings
from services.writing.writing_input_guards import WritingGuardResult

# criteria_analysis / scores key → criterion code, the order SynthesisService uses
_CRITERIA = {
    "task_response": "ta",
    "coherence_cohesion": "cc",
    "lexical_resource": "lr",
    "grammatical_range_and_accuracy": "gra",
}


def _advice(task: WritingTask) -> str:
    return (f"Viết đủ ít nhất {MIN_WORDS[task]} từ, trả lời trọn vẹn đề bài, "
            "chia đoạn rõ ràng thì bài mới được chấm đầy đủ các tiêu chí.")


def short_essay_result(task: WritingTask, essay: str, guard: WritingGuardResult) -> dict | None:
    """The final result for an essay too short to grade, or None when the LLM should grade it."""
    items = flat_length_ceilings(task, guard.effective_word_count)
    if not items:
        return None
    band, note = items[0].max_band, items[0].note
    criterion_block = {
        "sub_criteria": {},
        "sub_levels": {},
        "feedback": {"strengths": [], "areas_to_improve": [note, _advice(task)]},
    }
    result = {
        "task_type": task,
        "scores": {"overall_band": band, **{key: band for key in _CRITERIA}},
        "criteria_analysis": {key: {**criterion_block, "feedback": {**criterion_block["feedback"]}}
                              for key in _CRITERIA},
        "inline_annotations": [],
        "overall_upgraded_essay": essay,
        "word_count": len(essay.split()),
        "effective_word_count": guard.effective_word_count,
        "copied_prompt_words": guard.copied_prompt_words,
        "pipeline": "length_rule",
        "model": None,              # no LLM call: grading_runs.model stays empty, cost 0
        "prompt_versions": {},
        "ceilings": WritingCeilings(tuple(items)).as_dict(),
    }
    if guard.warnings:
        result["guard_warnings"] = list(guard.warnings)
    return result
