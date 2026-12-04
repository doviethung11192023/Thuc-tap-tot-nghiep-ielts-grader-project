"""
LLM Evaluator service — executes the four criterion passes (TA/CC/LR/GRA)
in parallel and validates each JSON output.
"""
from __future__ import annotations

import asyncio
import json
import logging
from typing import Callable, TypeVar

from schemas.llm_output import AgentCriterionOutput, AllAgentOutputs
from services.llm.llm_client import get_async_llm_client, llm_extra_body, strip_markdown_fence, trace_options
from services.langfuse.usage_meter import record_usage
from services.llm.prompt_builder import CriterionPrompts, CompiledPrompt
from services.langfuse.prompt_manager import AgentCriterion
from utils.band_rounding import normalize_band

logger = logging.getLogger(__name__)

T = TypeVar("T")

_REQUIRED_KEYS = {"band", "summary", "strengths", "issues", "improvements"}


def _parse_and_validate(raw_text: str) -> AgentCriterionOutput:
    return validate_criterion(json.loads(strip_markdown_fence(raw_text)))


def read_task_flags(data: object) -> dict | None:
    """The optional `task_flags` object of an LLM reply; anything that is not an object is ignored."""
    flags = data.get("task_flags") if isinstance(data, dict) else None
    return flags if isinstance(flags, dict) else None


def _parse_with_task_flags(raw_text: str) -> tuple[AgentCriterionOutput, dict | None]:
    """Task 1 TA carries `task_flags` inside its own object (validate_criterion drops unknown keys)."""
    data = json.loads(strip_markdown_fence(raw_text))
    return validate_criterion(data), read_task_flags(data)


def validate_criterion(data: object) -> AgentCriterionOutput:
    """Check required keys + basic types; band snapped to [0, 9] / 0.5."""
    if not isinstance(data, dict):
        raise ValueError("JSON must be an object")

    missing = _REQUIRED_KEYS - data.keys()
    if missing:
        raise ValueError(f"Missing keys: {missing}")

    if isinstance(data["band"], bool) or not isinstance(data["band"], (int, float)):
        raise ValueError("band must be a number")

    for key in ("strengths", "issues", "improvements"):
        if not isinstance(data[key], list):
            data[key] = []

    return AgentCriterionOutput(
        band=normalize_band(data["band"]),
        summary=str(data["summary"]),
        strengths=data["strengths"],
        issues=data["issues"],
        improvements=data["improvements"],
    )


async def call_llm_json(
    label: str,
    compiled_prompt: CompiledPrompt,
    parse: Callable[[str], T],
    model: str,
    max_retries: int = 2,
    extra_body: dict | None = None,
    json_mode: bool = True,
) -> T:
    """Call the LLM and parse its output, retrying when the output is invalid."""
    client = get_async_llm_client()
    messages = list(compiled_prompt.messages)
    options = {"response_format": {"type": "json_object"}} if json_mode else {}

    for attempt in range(max_retries + 1):
        raw_content = ""
        try:
            response = await client.chat.completions.create(
                model=model,
                messages=messages,
                temperature=compiled_prompt.temperature,
                max_tokens=compiled_prompt.max_tokens,
                **trace_options(compiled_prompt),
                extra_body=llm_extra_body() if extra_body is None else extra_body,
                **options,
            )
            record_usage(response, model)     # tokens count even when the output is then rejected
            choice = response.choices[0]
            if choice.finish_reason == "length":
                # qwen-flash can loop on whitespace in JSON mode. The text is unusable, so
                # raw_content stays empty and the retry starts again from the original prompt.
                raise ValueError("Output reached max_tokens")
            raw_content = choice.message.content or "{}"
            return parse(raw_content)
        except Exception as e:
            if attempt == max_retries:
                logger.error("Failed to evaluate %s after %d retries: %s", label, max_retries, e)
                raise

            logger.warning("Retry %d/%d for %s due to error: %s", attempt + 1, max_retries, label, e)
            if raw_content:
                # The model answered but the JSON was invalid → ask it to fix its own output.
                messages.append({"role": "assistant", "content": raw_content})
                messages.append({
                    "role": "user",
                    "content": (
                        f"Your previous output failed JSON validation with error: {e}. "
                        "Please return ONLY a valid JSON object matching the required schema."
                    ),
                })
            else:
                # Transport/API error → back off before retrying the same request.
                await asyncio.sleep(2 ** attempt)

    raise RuntimeError("unreachable")


async def evaluate_criterion(
    criterion: AgentCriterion,
    compiled_prompt: CompiledPrompt,
    max_retries: int = 2,
) -> AgentCriterionOutput:
    """Call the LLM for one criterion with the model from its prompt config, or the default."""
    return await call_llm_json(
        criterion, compiled_prompt, _parse_and_validate, compiled_prompt.model, max_retries
    )


async def evaluate_all_criteria(prompts: CriterionPrompts) -> AllAgentOutputs:
    """Run all 4 LLM calls in parallel; the TA reply's `task_flags` go on the result."""
    (ta_out, task_flags), cc_out, lr_out, gra_out = await asyncio.gather(
        call_llm_json("ta", prompts.ta, _parse_with_task_flags, prompts.ta.model),
        evaluate_criterion("cc", prompts.cc),
        evaluate_criterion("lr", prompts.lr),
        evaluate_criterion("gra", prompts.gra),
    )
    return AllAgentOutputs(ta=ta_out, cc=cc_out, lr=lr_out, gra=gra_out, task_flags=task_flags)
