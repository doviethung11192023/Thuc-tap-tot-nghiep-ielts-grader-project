"""
Synthesis service (Phase E/F) — consolidates the four criterion outputs with the
REWRITE prompt (Task 1 or Task 2 variant) and builds the final frontend JSON.

Output keys are consumed by backend/app/worker/tasks.py and must stay stable:
scores, criteria_analysis, inline_annotations, overall_upgraded_essay,
word_count, task_type.
"""
from __future__ import annotations

import asyncio
import json
import logging
from dataclasses import asdict, replace
from typing import TYPE_CHECKING

from services.langfuse.prompt_manager import PromptManager, WritingTask
from services.llm.llm_client import get_async_llm_client, llm_extra_body, strip_markdown_fence, trace_options
from services.langfuse.usage_meter import record_usage
from schemas.llm_output import AgentCriterionOutput, AllAgentOutputs
from services.writing.sub_indicator_levels import clamp_levels, task_sub_levels
from utils.annotation_normalizer import apply_corrections, drop_unsupported_numbers, locate_and_dedupe
from utils.self_talk_filter import has_self_talk, strip_self_talk

if TYPE_CHECKING:
    from services.writing.key_point_checker import KeyPointCheck

logger = logging.getLogger(__name__)

# criteria_analysis key → attribute on AllAgentOutputs
_CRITERIA = {
    "task_response": "ta",
    "coherence_cohesion": "cc",
    "lexical_resource": "lr",
    "grammatical_range_and_accuracy": "gra",
}


def _map_items(items: list) -> list[str]:
    """Flatten agent strength/issue objects into display strings."""
    res = []
    for i in items:
        if isinstance(i, str):
            res.append(i)
        elif isinstance(i, dict):
            val = i.get("issue") or i.get("strength") or i.get("description") or i.get("point")
            if not val and len(i) > 0:
                val = str(list(i.values())[0])
            res.append(str(val) if val else str(i))
        else:
            res.append(str(i))
    return res


def _is_debated(item: object, essay_raw: str) -> bool:
    """A grading point the model argued about in its own notes ("Actually, 'cost' is correct. Let's look
    for other errors"). `evidence` quotes the essay, so it is skipped when the essay itself talks like that."""
    if not isinstance(item, dict):
        return has_self_talk(str(item))
    skip = {"evidence"} if has_self_talk(essay_raw) else set()
    return any(isinstance(v, str) and k not in skip and has_self_talk(v) for k, v in item.items())


def drop_debated_points(outputs: AllAgentOutputs, essay_raw: str) -> AllAgentOutputs:
    """Copy of the four criterion outputs without debated points, so the rewrite step cannot turn a point
    the grader itself doubted into an annotation. Bands are untouched."""
    cleaned = {}
    for attr in _CRITERIA.values():
        agent = getattr(outputs, attr)
        lists = {name: [i for i in getattr(agent, name) if not _is_debated(i, essay_raw)]
                 for name in ("strengths", "issues", "improvements")}
        dropped = sum(len(getattr(agent, name)) - len(kept) for name, kept in lists.items())
        if dropped:
            logger.warning("%d debated grading point(s) dropped for %s", dropped, attr)
        cleaned[attr] = replace(agent, summary=strip_self_talk(agent.summary), **lists)
    return replace(outputs, **cleaned)


def _criterion_block(llm_criteria: dict, key: str, agent: AgentCriterionOutput,
                     key_check: dict | None = None) -> dict:
    node = llm_criteria.get(key, {}) if isinstance(llm_criteria, dict) else {}
    raw_levels = node.get("sub_levels") if isinstance(node, dict) else None
    sub_levels = task_sub_levels(raw_levels, agent.band, key_check) if key == "task_response" \
        else clamp_levels(raw_levels, agent.band)
    sub = node.get("sub_criteria", node) if isinstance(node, dict) else {}
    # Frontend renders sub_criteria as Record<string, string>.
    sub = {str(k): v if isinstance(v, str) else json.dumps(v, ensure_ascii=False)
           for k, v in sub.items()} if isinstance(sub, dict) else {}
    sub = {k: text for k, v in sub.items() if (text := strip_self_talk(v))}
    return {
        "sub_criteria": sub,
        "sub_levels": sub_levels,
        "feedback": {
            "strengths": _map_items(agent.strengths),
            "areas_to_improve": _map_items(agent.issues),
        },
    }


class SynthesisService:
    def __init__(self, prompt_manager: PromptManager | None = None):
        self.prompt_manager = prompt_manager or PromptManager()
        self.client = get_async_llm_client()

    async def _call_rewrite_llm(self, compiled, max_retries: int) -> dict:
        messages = list(compiled.messages)
        for attempt in range(max_retries + 1):
            raw_content = ""
            try:
                response = await self.client.chat.completions.create(
                    model=compiled.model,
                    messages=messages,
                    temperature=compiled.temperature,
                    max_tokens=compiled.max_tokens,
                    **trace_options(compiled),
                    response_format={"type": "json_object"},
                    extra_body=llm_extra_body(),
                )
                record_usage(response, compiled.model)
                raw_content = response.choices[0].message.content or "{}"
                data = json.loads(strip_markdown_fence(raw_content))
                if not isinstance(data, dict):
                    raise ValueError("Rewrite output must be a JSON object")
                return data
            except Exception as e:
                if attempt == max_retries:
                    logger.error("Rewrite Agent failed after %d retries: %s", max_retries, e)
                    raise
                logger.warning("Rewrite retry %d/%d: %s", attempt + 1, max_retries, e)
                if raw_content:
                    messages.append({"role": "assistant", "content": raw_content})
                    messages.append({
                        "role": "user",
                        "content": f"Your previous output failed JSON validation with error: {e}. Return ONLY valid JSON.",
                    })
                else:
                    await asyncio.sleep(2 ** attempt)
        raise RuntimeError("unreachable")

    async def synthesize_and_rewrite(
        self,
        title: str,
        essay_raw: str,
        all_agent_outputs: AllAgentOutputs,
        max_retries: int = 2,
        task: WritingTask = "task2",
        visual_description: str = "",
        key_check: "KeyPointCheck | None" = None,
    ) -> dict:
        all_agent_outputs = drop_debated_points(all_agent_outputs, essay_raw)
        feedback = {
            f"{attr}_feedback": json.dumps(asdict(getattr(all_agent_outputs, attr)), ensure_ascii=False)
            for attr in _CRITERIA.values()
        }
        compiled = await asyncio.to_thread(
            self.prompt_manager.get_rewrite_prompt,
            title=title,
            essay=essay_raw,
            task=task,
            visual_description=visual_description,
            **feedback,
        )

        llm_json = await self._call_rewrite_llm(compiled, max_retries)

        # Span resolution can fall back to a CPU-heavy fuzzy search → run off the event loop.
        annotations = await asyncio.to_thread(
            locate_and_dedupe, llm_json.get("inline_annotations", []), essay_raw
        )
        if task == "task1":
            annotations = drop_unsupported_numbers(annotations, visual_description)

        llm_criteria = llm_json.get("criteria_analysis", {})
        return {
            "task_type": task,
            "scores": {
                "overall_band": all_agent_outputs.overall_band,
                **{key: getattr(all_agent_outputs, attr).band for key, attr in _CRITERIA.items()},
            },
            "criteria_analysis": {
                key: _criterion_block(llm_criteria, key, getattr(all_agent_outputs, attr),
                                      key_check.to_dict() if key_check else None)
                for key, attr in _CRITERIA.items()
            },
            "inline_annotations": annotations,
            "overall_upgraded_essay": apply_corrections(essay_raw, annotations),
            "word_count": len(essay_raw.split()),
        }
