"""Bộ định tuyến LLM động cho AI Tutor — ủy quyền transport/pooling cho llm_sse_transport."""
from typing import Any, AsyncIterator, Dict, Optional

from settings.config import get_settings
from services.runtime_config.request_runtime_config import current_runtime_config
from services.llm.sse_transport import (
    DEFAULT_URLS,
    get_env_provider_status as _shared_provider_status,
    ping_llm_model,
    resolve_api_key as _shared_resolve_api_key,
    stream_openai_compatible_sse,
)
from services.tutor.prompts import build_tutor_messages, extract_spoiler_guard_data
from services.tutor.spoiler_guard import _AntiSpoilerStreamFilter
from services.tutor.stream_telemetry import estimate_context_breakdown

__all__ = [
    "DEFAULT_URLS",
    "_AntiSpoilerStreamFilter",
    "get_env_provider_status",
    "ping_tutor_model",
    "stream_tutor_sse",
]


def get_env_provider_status() -> Dict[str, Any]:
    """Trả trạng thái boolean của các nguồn LLM trong .env AI Engine / Service AI (không trả raw key)."""
    return _shared_provider_status(
        settings_getter=lambda: get_settings(),
        runtime_config_getter=lambda: current_runtime_config(),
    )


def _resolve_api_key(provider: str, override_key: Optional[str]) -> str:
    return _shared_resolve_api_key(
        provider,
        override_key,
        settings_getter=lambda: get_settings(),
        runtime_config_getter=lambda: current_runtime_config(),
    )


async def ping_tutor_model(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Kiểm tra kết nối thực tế tới provider/model/base_url/api_key Admin đang cấu hình."""
    return await ping_llm_model(
        payload,
        settings_getter=lambda: get_settings(),
        runtime_config_getter=lambda: current_runtime_config(),
    )


async def stream_tutor_sse(payload: Dict[str, Any]) -> AsyncIterator[str]:
    """Stream SSE từng token với Failover tự động Primary -> Failover, AntiSpoilerGuard và Token Telemetry."""
    messages = build_tutor_messages(payload)
    ctx_breakdown = estimate_context_breakdown(messages, payload)
    lang = "en" if str(payload.get("language") or "vi").lower() == "en" else "vi"
    strict_guard = str(payload.get("anti_spoiler_mode") or "strict") == "strict" and not bool(payload.get("unlock_answer", False))
    guard_questions = payload.get("questions") or [
        q for g in (payload.get("section_groups") or []) for q in (g.get("questions") or [])
    ]
    spoiler_terms, spoiler_letters = extract_spoiler_guard_data(guard_questions)
    spoiler_filter = _AntiSpoilerStreamFilter(spoiler_terms, strict_guard, lang, option_letters=spoiler_letters)

    base_max_tok = int(payload.get("max_output_tokens") or 420)
    target_nos = payload.get("target_question_nos") or []
    eff_max_tok = max(base_max_tok, 700) if len(target_nos) > 1 else base_max_tok

    async for evt in stream_openai_compatible_sse(
        payload=payload,
        messages=messages,
        ctx_breakdown=ctx_breakdown,
        max_tokens=eff_max_tok,
        feed_fn=spoiler_filter.feed,
        flush_fn=spoiler_filter.flush,
        done_extras_fn=lambda: {"redacted": spoiler_filter.redacted},
        redaction_count_fn=lambda: spoiler_filter.redaction_count,
        settings_getter=lambda: get_settings(),
        runtime_config_getter=lambda: current_runtime_config(),
    ):
        yield evt
