from __future__ import annotations
import json
from dataclasses import dataclass
from itertools import groupby

from schemas.tool_output import (
    ProcessedEssay,
    LexicalStatsResult,
)
from schemas.task_type import TaskTypeResult
from functools import lru_cache
from typing import TYPE_CHECKING

from services.langfuse.prompt_manager import PromptManager, CompiledPrompt, WritingTask
from utils.essay_formatter import format_annotated_essay, format_indexed_essay


if TYPE_CHECKING:
    from services.writing.reference_corpus import BandLadder


@dataclass
class CriterionPrompts:
    ta: CompiledPrompt
    cc: CompiledPrompt
    lr: CompiledPrompt
    gra: CompiledPrompt

    def items(self) -> list[tuple[str, CompiledPrompt]]:
        return [("ta", self.ta), ("cc", self.cc), ("lr", self.lr), ("gra", self.gra)]

    def model_label(self) -> str:
        """Model text for grading_runs.model: one name, or "ta=a; cc,lr,gra=b" when criteria differ."""
        groups: dict[str, list[str]] = {}
        for name, compiled in self.items():
            groups.setdefault(compiled.model, []).append(name)
        if len(groups) == 1:
            return next(iter(groups))
        return "; ".join(f"{','.join(names)}={model}" for model, names in groups.items())

    def prompt_versions(self) -> dict[str, int | None]:
        """Langfuse version per criterion; the model of each call is in that version's config."""
        return {name: getattr(compiled.langfuse_prompt, "version", None) for name, compiled in self.items()}


# ── Private helpers (serialize tool outputs to JSON-safe dicts) ───────────────

def _build_lexical_stats(lex: LexicalStatsResult) -> dict:
    """Serialize LR tool findings into a JSON-serializable dict."""
    return {
        "repetition": [
            {"word": r.word, "count": r.count}
            for r in lex.repeated_words[:20]
        ],
        "lexical_density": round(lex.lexical_density, 3),
        "type_token_ratio": round(lex.type_token_ratio, 3),
    }


# Grammar findings no longer come from a tool (LanguageTool removed 2026-11-29). The deployed prompts still
# compile a `grammar` variable, so it keeps a neutral value until the owner drops it in a new Langfuse version.
GRAMMAR_NOT_AVAILABLE = "Not available — assess grammar and spelling directly from the essay."


# Prepended to the title for the shared CC / LR / GRA prompts (written for Task 2)
# so the examiners apply Task 1 conventions.
TASK1_CONTEXT_HEADER = (
    "[IELTS ACADEMIC WRITING TASK 1 — a report describing visual information. "
    "Minimum 150 words. An overview replaces the conclusion; no opinion is expected. "
    "Apply the band descriptors in the context of a Task 1 report.]"
)

MIN_WORDS: dict[str, int] = {"task1": 150, "task2": 250}


@lru_cache(maxsize=1)
def get_prompt_manager() -> PromptManager:
    """Created lazily so importing this module never touches Langfuse."""
    return PromptManager()


def task1_title(title: str) -> str:
    return f"{TASK1_CONTEXT_HEADER}\n\n{title}".strip()


def as_data(text: str) -> str:
    """Stop learner text from closing the tag that marks it as material, not instructions.

    The tags and the rule that goes with them are in the Langfuse prompts (<essay>, <report>, <transcript>).
    """
    return text.replace("<", "(").replace(">", ")")


# ── Public API ────────────────────────────────────────────────────────────────

def build_criterion_prompts(
    processed: ProcessedEssay,
    task_type: TaskTypeResult,
    lex_result: LexicalStatsResult,
    task: WritingTask = "task1",
    visual_description: str = "",
) -> CriterionPrompts:
    """
    Build one CompiledPrompt per criterion for the Task 1 criterion agents
    (Task 2 grades in one call, see build_grade_prompt).

    TA uses the Task 1 prompt (+ visual description); the shared CC / LR / GRA
    prompts get a Task 1 context header.
    """
    pm = get_prompt_manager()
    annotated_essay = as_data(format_annotated_essay(processed))
    indexed_essay = as_data(format_indexed_essay(processed))
    shared = {"word_count": processed.word_count, "task": task}
    title = task1_title(processed.title) if task == "task1" else processed.title

    ta_extra = {"visual_description": visual_description} if task == "task1" else {}

    return CriterionPrompts(
        ta=pm.get_agent_prompt(
            "ta",
            title=processed.title,
            essay=annotated_essay,
            task_type_knowledge=f"# TASK TYPE\n{task_type.task_type}\n\n{task_type.description}",
            **ta_extra,
            **shared,
        ),
        cc=pm.get_agent_prompt(
            "cc",
            title=title,
            essay=annotated_essay,
            **shared,
        ),
        lr=pm.get_agent_prompt(
            "lr",
            title=title,
            essay=indexed_essay,
            lexical_stats=_build_lexical_stats(lex_result),
            **shared,
        ),
        gra=pm.get_agent_prompt(
            "gra",
            title=title,
            essay=indexed_essay,
            grammar=GRAMMAR_NOT_AVAILABLE,
            **shared,
        ),
    )


def format_references(ladder: "BandLadder") -> str:
    if not ladder.references:
        return "(none available)"
    return "\n\n".join(
        f'<example band="{reference.band:.1f}">\n'
        f"Question: {as_data(reference.prompt)}\n\n{as_data(reference.essay)}\n</example>"
        for reference in ladder.references
    )


def build_grade_prompt(
    processed: ProcessedEssay,
    essay_type: str,
    ladder: "BandLadder",
    lex_result: LexicalStatsResult,
) -> CompiledPrompt:
    """One prompt for all four Task 2 criteria; tool metrics are information only."""
    signals = {"grammar": GRAMMAR_NOT_AVAILABLE, "lexical": _build_lexical_stats(lex_result)}
    return get_prompt_manager().get_grade_prompt(
        essay_type=essay_type,
        references=format_references(ladder),
        title=processed.title,
        word_count=processed.word_count,
        text_signals=json.dumps(signals),
        essay=as_data(format_annotated_essay(processed)),
    )
