"""
Grading pipeline orchestration for IELTS Writing Task 1 and Task 2.

An essay too short to grade (writing_length_shortcut) returns a code-fixed band before any
LLM call. Task 2 always runs the reference flow (task2_reference_pipeline): one grading call with
band-ladder references. A missing reference corpus raises ReferenceCorpusError (the route
answers 503); there is no fallback flow.

Task 1 phases:
  A  preprocess (sentences / paragraphs / word count)
  B  vision chart describer (or the Admin-approved answer key) + spaCy lexical stats
  C  Langfuse criterion prompts
  D  four criterion agents in parallel (TA/CC/LR/GRA), then code-owned ceilings
  E/F synthesis, inline annotations, upgraded report

Every synchronous / blocking step runs in a worker thread so concurrent
requests (e.g. Task 1 and Task 2 of one attempt) do not block each other.
"""
from __future__ import annotations

import asyncio
import logging
import time

from schemas.answer_key import parse_key_or_none
from schemas.input import EssayInput
from schemas.task_type import TaskTypeResult
from services.writing.chart_describer import describe_chart
from services.writing.key_point_checker import run_key_point_check
from services.langfuse.prompt_manager import PromptFetchError, WritingTask
from services.llm.llm_evaluator import evaluate_all_criteria
from services.llm.prompt_builder import build_criterion_prompts, get_prompt_manager
from services.writing.synthesis_service import SynthesisService
from services.writing.task2_reference_pipeline import run_task2_reference_pipeline
from services.writing.task1_type_knowledge import get_task1_type
from services.writing.writing_band_ceilings import cap_graded_essay
from services.writing.writing_input_guards import analyze_writing_input, apply_writing_caps
from services.writing.writing_length_shortcut import short_essay_result
from handlers.lexical_stats import compute as compute_lexical
from utils.preprocessor import count_words, preprocess

logger = logging.getLogger(__name__)


__all__ = ["PromptFetchError", "normalize_task", "run_grading_pipeline", "warm_up_nlp_tools"]


def normalize_task(task_type: str | None) -> WritingTask:
    """Anything other than an explicit Task 1 is graded as Task 2 (backward compatible)."""
    value = (task_type or "").strip().lower().replace(" ", "").replace("_", "")
    return "task1" if value in ("task1", "1", "t1", "writingtask1") else "task2"


def warm_up_nlp_tools() -> None:
    """Load spaCy once at startup instead of on the first request."""
    sample = preprocess(EssayInput(title="warm up", essay="This is a short warm up sentence."))
    compute_lexical(sample)


async def run_grading_pipeline(
    title: str,
    essay: str,
    task_type: str | None = None,
    image_url: str | None = None,
    answer_key: dict | None = None,
) -> dict:
    """`answer_key` (Task 1, Admin-approved) replaces the vision pass and enables the key-point check.
    Task 2 raises ReferenceCorpusError when the reference corpus is unavailable."""
    task = normalize_task(task_type)
    guard = analyze_writing_input(title, essay, count_words)
    # Too short to grade: the band is fixed in code, no LLM call (≤ 20 words → 1.0, < 20% → 2.0).
    shortcut = short_essay_result(task, essay, guard)
    if shortcut is not None:
        logger.info("Writing %s graded by length rule: %d words → band %.1f",
                    task, guard.effective_word_count, shortcut["scores"]["overall_band"])
        return shortcut
    if task == "task2":
        return await run_task2_reference_pipeline(title, essay, guard=guard)

    started = time.perf_counter()
    logger.info("Grading pipeline started — %s | essay: %d chars", task, len(essay))

    # Phase A
    processed = await asyncio.to_thread(preprocess, EssayInput(title=title, essay=essay))
    if guard.copied_prompt_words > 0:
        processed.word_count = guard.effective_word_count

    # Phase B — task-type knowledge from the approved key, else from the vision pass, with the NLP tools
    visual = None
    key = parse_key_or_none(answer_key)
    if key:   # approved answer key: no image reading (spec 006, ADR-30)
        lex_result = await asyncio.to_thread(compute_lexical, processed)
        task_type_result: TaskTypeResult = get_task1_type(key.visual_type)
    else:
        visual, lex_result = await asyncio.gather(
            describe_chart(title, image_url, get_prompt_manager()),
            asyncio.to_thread(compute_lexical, processed),
        )
        task_type_result = get_task1_type(visual.chart_type)
    logger.info("[Phase B] ✓ type=%s", task_type_result.task_type)

    visual_text = key.to_prompt_text() if key else (visual.to_prompt_text() if visual else "")
    guard_notice = guard.prompt_notice()
    prompt_visual = "\n\n".join(p for p in (visual_text, guard_notice) if p)

    # Phase C (raises PromptFetchError when Langfuse is unavailable)
    prompts = await asyncio.to_thread(
        build_criterion_prompts,
        processed=processed,
        task_type=task_type_result,
        lex_result=lex_result,
        task=task,
        visual_description=prompt_visual,
    )

    # Phase D (+ key-point extraction in parallel when a key exists)
    results, key_check = await asyncio.gather(
        evaluate_all_criteria(prompts), run_key_point_check(essay, key, get_prompt_manager()))
    applied_warnings = apply_writing_caps(results, guard, key_check)
    logger.info(
        "[Phase D] ✓ TA=%.1f CC=%.1f LR=%.1f GRA=%.1f | warnings=%s",
        results.ta.band, results.cc.band, results.lr.band, results.gra.band, applied_warnings,
    )
    # Code-owned ceilings before synthesis, so feedback and rewrite see the capped bands (spec 009).
    ceilings = cap_graded_essay(task, processed, results)

    # Phase E/F
    synthesis = SynthesisService(prompt_manager=get_prompt_manager())
    extra_desc = key_check.to_prompt_text() if key_check else ""
    if "task1_inaccurate_key_points" in applied_warnings:
        extra_desc += "\nGUARD NOTICE: Most checked Task 1 key-point figures are inaccurate; Task Achievement is capped at <= 4.0."
    final_json = await synthesis.synthesize_and_rewrite(
        title=title, essay_raw=essay, all_agent_outputs=results, task=task,
        visual_description=prompt_visual + extra_desc,
        key_check=key_check,
    )

    if guard.copied_split_words > 0 and "word_count" in final_json:
        final_json["raw_word_count"] = final_json["word_count"]
        final_json["word_count"] = max(0, final_json["word_count"] - guard.copied_split_words)
    final_json["effective_word_count"] = guard.effective_word_count
    final_json["copied_prompt_words"] = guard.copied_prompt_words
    if applied_warnings:
        final_json["guard_warnings"] = applied_warnings

    final_json["pipeline"] = "criteria"
    final_json["task_subtype"] = task_type_result.task_type
    final_json["model"] = prompts.model_label()  # backend ghi vào grading_runs.model (FR-30)
    final_json["prompt_versions"] = prompts.prompt_versions()
    if visual is not None:
        final_json["visual_analysis"] = visual.to_dict()
    final_json["chart_source"] = "answer_key" if key else "image"
    final_json["ceilings"] = ceilings.as_dict()
    if key_check is not None:
        final_json["key_point_check"] = key_check.to_dict()

    logger.info(
        "Grading pipeline completed in %.1fs — overall band %.1f | annotations %d",
        time.perf_counter() - started,
        final_json["scores"]["overall_band"],
        len(final_json["inline_annotations"]),
    )
    return final_json
