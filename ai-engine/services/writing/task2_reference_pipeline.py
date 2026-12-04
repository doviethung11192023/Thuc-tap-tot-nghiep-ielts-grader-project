"""
Task 2 reference flow: classify, select a band ladder, grade once, apply ceilings, rewrite.

The model judges against the Band Descriptors and graded examples. Tool metrics go
in as information only. Overall band stays in code (AllAgentOutputs.overall_band).
"""
from __future__ import annotations

import asyncio
import json
import logging
import time
from dataclasses import dataclass

from handlers.lexical_stats import compute as compute_lexical
from schemas.input import EssayInput
from schemas.llm_output import AllAgentOutputs
from schemas.task_type import TaskTypeResult
from services.langfuse.prompt_manager import CompiledPrompt
from services.writing.holistic_grader import grade_all_criteria
from services.llm.prompt_builder import build_grade_prompt, get_prompt_manager
from services.writing.reference_corpus import BandLadder, select_ladder
from services.writing.synthesis_service import SynthesisService
from services.writing.task_type_classifier import classify_task_type
from services.writing.writing_band_ceilings import WritingCeilings, cap_graded_essay
from services.writing.writing_input_guards import WritingGuardResult, analyze_writing_input, apply_writing_caps
from utils.preprocessor import count_words, preprocess

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class Task2Grading:
    """Everything the grading stage produced, before synthesis and rewrite."""
    task_type: TaskTypeResult
    ladder: BandLadder
    compiled: CompiledPrompt
    results: AllAgentOutputs        # bands already capped by `ceilings`
    ceilings: WritingCeilings
    guard: WritingGuardResult
    guard_warnings: tuple[str, ...] = ()


async def grade_task2_with_ceilings(
    title: str,
    essay: str,
    guard: WritingGuardResult | None = None,
) -> Task2Grading:
    """Classify, select the ladder, grade once, then apply the code-owned ceilings.
    Shared by the pipeline and scripts/evaluate_grading_leniency.py so the eval matches production."""
    active_guard = guard or analyze_writing_input(title, essay, count_words)
    processed = await asyncio.to_thread(preprocess, EssayInput(title=title, essay=essay))
    if active_guard.copied_prompt_words > 0:
        processed.word_count = active_guard.effective_word_count
    task_type, lex_result = await asyncio.gather(
        asyncio.to_thread(classify_task_type, processed.title),
        asyncio.to_thread(compute_lexical, processed),
    )
    ladder = await asyncio.to_thread(select_ladder, task_type.task_type, essay)
    compiled = await asyncio.to_thread(
        build_grade_prompt, processed, task_type.task_type, ladder, lex_result
    )

    results = await grade_all_criteria(compiled)
    applied_warnings = apply_writing_caps(results, active_guard)
    logger.info(
        "[Reference flow] type=%s via %s | TA=%.1f CC=%.1f LR=%.1f GRA=%.1f | warnings=%s",
        task_type.task_type, task_type.classifier,
        results.ta.band, results.cc.band, results.lr.band, results.gra.band, applied_warnings,
    )
    # Code-owned ceilings before synthesis, so feedback and rewrite see the capped bands (spec 009).
    ceilings = cap_graded_essay("task2", processed, results)
    return Task2Grading(
        task_type, ladder, compiled, results, ceilings, active_guard, tuple(applied_warnings)
    )


async def run_task2_reference_pipeline(
    title: str,
    essay: str,
    guard: WritingGuardResult | None = None,
) -> dict:
    started = time.perf_counter()
    graded = await grade_task2_with_ceilings(title, essay, guard=guard)
    task_type, ladder, compiled, results = graded.task_type, graded.ladder, graded.compiled, graded.results
    active_guard = graded.guard
    applied_warnings = list(graded.guard_warnings)

    synthesis = SynthesisService(prompt_manager=get_prompt_manager())
    final_json = await synthesis.synthesize_and_rewrite(
        title=title, essay_raw=essay, all_agent_outputs=results, task="task2",
        visual_description=active_guard.prompt_notice(),
    )
    if active_guard.copied_split_words > 0 and "word_count" in final_json:
        final_json["raw_word_count"] = final_json["word_count"]
        final_json["word_count"] = max(0, final_json["word_count"] - active_guard.copied_split_words)
    final_json["effective_word_count"] = active_guard.effective_word_count
    final_json["copied_prompt_words"] = active_guard.copied_prompt_words
    if applied_warnings:
        final_json["guard_warnings"] = applied_warnings
    final_json.update({
        "pipeline": "reference",
        "task_subtype": task_type.task_type,
        "essay_type": task_type.task_type,
        "classifier": task_type.classifier,
        "references": [{"id": r.id, "band": r.band} for r in ladder.references],
        "reference_gaps": list(ladder.gaps),
        "model": compiled.model,
        "prompt_versions": {"grade": getattr(compiled.langfuse_prompt, "version", None)},
        "ceilings": graded.ceilings.as_dict(),
    })
    logger.info(
        "Reference flow completed in %.1fs: overall band %.1f | references %s",
        time.perf_counter() - started,
        final_json["scores"]["overall_band"],
        json.dumps(final_json["references"]),
    )
    return final_json
