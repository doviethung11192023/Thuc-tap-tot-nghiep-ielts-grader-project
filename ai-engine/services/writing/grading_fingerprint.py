"""
Fingerprint of the grading setup for one Writing task (spec 006 US4).

The Core API reuses an earlier result only when the essay, the task material and this fingerprint
all match, so any change of pipeline, model or production prompt version forces a fresh grading.
"""
from __future__ import annotations

import hashlib
import json

from services.langfuse.prompt_manager import PromptManager
from services.runtime_config.request_runtime_config import current_runtime_config
from services.langfuse.prompt_registry import (
    CHART_PROMPT_NAME, CLASSIFY_PROMPT_NAME, GRADE_PROMPT_NAME, KEYCHECK_PROMPT_NAME, PROMPT_NAMES,
    REWRITE_PROMPT_NAMES, TASK1_PROMPT_NAMES, VISUAL_CLASSIFY_PROMPT_NAME,
)
from settings.config import get_settings

# Bump when code-owned rules change the bands or the feedback, so cached results are graded again.
# 2: Writing band ceilings (spec 009) and Task 2 always on the reference flow.
# 3: annotations and comments containing the model's self-talk are removed.
# 4: a single line break between paragraphs reaches the model as a paragraph break.
_CODE_RULES_VERSION = 4


def prompt_names_for(task: str) -> list[str]:
    if task == "task1":
        return [TASK1_PROMPT_NAMES["ta"], PROMPT_NAMES["cc"], PROMPT_NAMES["lr"], PROMPT_NAMES["gra"],
                REWRITE_PROMPT_NAMES["task1"], CHART_PROMPT_NAME, VISUAL_CLASSIFY_PROMPT_NAME, KEYCHECK_PROMPT_NAME]
    return [CLASSIFY_PROMPT_NAME, GRADE_PROMPT_NAME, REWRITE_PROMPT_NAMES["task2"]]


def grading_fingerprint(task: str, pm: PromptManager) -> str:
    """Raises PromptFetchError when Langfuse is down: then nobody can grade, and nothing is reused."""
    s = get_settings()
    names = prompt_names_for(task)
    setup = {
        "task": task,
        "code_rules": _CODE_RULES_VERSION,
        "models": [s.default_llm_model, s.vision_llm_model, s.rewrite_llm_model, s.grade_llm_model,
                   s.essay_classifier],
        "prompts": {name: pm._fetch(name).version for name in names},
    }
    config = current_runtime_config()
    overrides = {step: o.model_dump(exclude_none=True) for step, o in config.steps.items()}
    if config.llm.enable_thinking is not None:      # thinking đổi lập luận và điểm → phải đổi dấu vân tay
        overrides["llm.enable_thinking"] = config.llm.enable_thinking
    if overrides:       # Admin overrides change the result, so they change the fingerprint (absent → unchanged hash)
        setup["admin_overrides"] = overrides
    return hashlib.sha256(json.dumps(setup, sort_keys=True).encode()).hexdigest()
