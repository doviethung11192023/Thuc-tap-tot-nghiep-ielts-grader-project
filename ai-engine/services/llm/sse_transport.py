"""Shared OpenAI-compatible SSE streaming transport, failover & bounded client pool."""
import asyncio
import hashlib
import json
from collections import OrderedDict
from time import perf_counter
from typing import Any, AsyncIterator, Callable, Dict, Optional, Tuple

from openai import AsyncOpenAI

from settings.config import get_settings
from services.runtime_config.request_runtime_config import current_runtime_config
from services.tutor.stream_telemetry import extract_usage_from_chunk, finalize_stream_telemetry

DEFAULT_URLS = {
    "qwen": "https://dashscope-intl.aliyuncs.com/compatible-mode/v1",
    "groq": "https://api.groq.com/openai/v1",
    "gemini": "https://generativelanguage.googleapis.com/v1beta/openai/",
    "openai_compatible": "https://api.openai.com/v1",
}

_MAX_CLIENT_POOL = 16
_CLIENT_POOL: "OrderedDict[Tuple[int, str, str, str, float], AsyncOpenAI]" = OrderedDict()


def runtime_dashscope_key(runtime_config_getter: Callable[[], Any] = current_runtime_config) -> str:
    """Resolve optional DashScope key stored in runtime Service AI config."""
    try:
        return (runtime_config_getter().keys.value("dashscope") or "").strip()
    except Exception:
        return ""


def get_env_provider_status(
    settings_getter: Callable[[], Any] = get_settings,
    runtime_config_getter: Callable[[], Any] = current_runtime_config,
) -> Dict[str, Any]:
    """Return configured boolean status of LLM providers (no raw keys)."""
    s = settings_getter()
    dash_key = runtime_dashscope_key(runtime_config_getter)
    return {
        "qwen": {"configured": bool(s.qwen_api_key or s.llm_api_key or dash_key), "default_model": s.default_llm_model, "base_url": s.default_base_url},
        "groq": {"configured": bool(s.groq_api_key), "default_model": "llama-3.3-70b-versatile", "base_url": DEFAULT_URLS["groq"]},
        "gemini": {"configured": bool(s.gemini_api_key), "default_model": "gemini-2.5-flash", "base_url": DEFAULT_URLS["gemini"]},
        "openai_compatible": {"configured": bool(s.llm_api_key), "default_model": "gpt-4o-mini", "base_url": DEFAULT_URLS["openai_compatible"]},
        "langfuse": {"configured": bool(s.langfuse_public_key and s.langfuse_secret_key)},
    }


def resolve_api_key(
    provider: str,
    override_key: Optional[str],
    settings_getter: Callable[[], Any] = get_settings,
    runtime_config_getter: Callable[[], Any] = current_runtime_config,
) -> str:
    if override_key and override_key.strip():
        return override_key.strip()
    s = settings_getter()
    if provider == "qwen":
        return runtime_dashscope_key(runtime_config_getter) or s.qwen_api_key or s.llm_api_key
    if provider == "groq":
        return s.groq_api_key
    if provider == "gemini":
        return s.gemini_api_key
    return s.llm_api_key or s.qwen_api_key or runtime_dashscope_key(runtime_config_getter)


def get_pooled_client(provider: str, base_url: str, api_key: str, timeout: float) -> AsyncOpenAI:
    url = (base_url or DEFAULT_URLS.get(provider) or DEFAULT_URLS["qwen"]).strip()
    try:
        loop_id = id(asyncio.get_running_loop())
    except RuntimeError:
        loop_id = 0
    key_hash = hashlib.sha256(api_key.encode("utf-8")).hexdigest()[:24]
    cache_key = (loop_id, provider, url, key_hash, round(float(timeout), 2))
    cached = _CLIENT_POOL.get(cache_key)
    if cached is not None:
        _CLIENT_POOL.move_to_end(cache_key)
        return cached
    client = AsyncOpenAI(api_key=api_key, base_url=url, timeout=timeout, max_retries=1)
    _CLIENT_POOL[cache_key] = client
    if len(_CLIENT_POOL) > _MAX_CLIENT_POOL:
        _CLIENT_POOL.popitem(last=False)
    return client


def extra_body(base_url: str, enable_thinking: bool) -> Dict[str, Any]:
    if "dashscope" in (base_url or "").lower():
        return {"enable_thinking": bool(enable_thinking)}
    return {}


async def open_usage_stream(client: AsyncOpenAI, kwargs: Dict[str, Any]) -> Any:
    """Prefer stream_options.include_usage, falling back if endpoint rejects it."""
    try:
        return await client.chat.completions.create(**{**kwargs, "stream_options": {"include_usage": True}})
    except Exception as exc:
        if "stream_options" in str(exc).lower() or "include_usage" in str(exc).lower():
            return await client.chat.completions.create(**kwargs)
        raise


async def ping_llm_model(
    payload: Dict[str, Any],
    settings_getter: Callable[[], Any] = get_settings,
    runtime_config_getter: Callable[[], Any] = current_runtime_config,
) -> Dict[str, Any]:
    provider = str(payload.get("provider") or "qwen").lower()
    model = str(payload.get("model") or "qwen-flash").strip()
    base_url = str(payload.get("base_url") or DEFAULT_URLS.get(provider, ""))
    api_key = resolve_api_key(provider, payload.get("api_key"), settings_getter, runtime_config_getter)
    if not api_key:
        return {"ok": False, "provider": provider, "model": model, "latency_ms": 0, "error": f"Chưa cấu hình API Key cho provider '{provider}'"}
    t0 = perf_counter()
    try:
        client = get_pooled_client(provider, base_url, api_key, float(payload.get("timeout_seconds") or 15))
        kwargs: Dict[str, Any] = {"model": model, "messages": [{"role": "user", "content": "Reply with OK only."}], "max_tokens": 12, "temperature": 0.0}
        eb = extra_body(base_url, bool(payload.get("enable_thinking", False)))
        if eb:
            kwargs["extra_body"] = eb
        resp = await client.chat.completions.create(**kwargs)
        text = (resp.choices[0].message.content or "").strip() if resp.choices else "OK"
        return {"ok": True, "provider": provider, "model": model, "latency_ms": round((perf_counter() - t0) * 1000, 1), "preview": text[:60], "usage": extract_usage_from_chunk(resp)}
    except Exception as exc:
        return {"ok": False, "provider": provider, "model": model, "latency_ms": round((perf_counter() - t0) * 1000, 1), "error": str(exc)[:260]}


def build_failover_targets(
    payload: Dict[str, Any],
    settings_getter: Callable[[], Any] = get_settings,
    runtime_config_getter: Callable[[], Any] = current_runtime_config,
) -> list[Dict[str, str]]:
    p_prov = str(payload.get("primary_provider") or "qwen").lower()
    targets = [{
        "role": "primary",
        "provider": p_prov,
        "model": str(payload.get("primary_model") or "qwen-flash"),
        "base_url": str(payload.get("primary_base_url") or DEFAULT_URLS.get(p_prov, DEFAULT_URLS["qwen"])),
        "api_key": resolve_api_key(p_prov, payload.get("primary_api_key"), settings_getter, runtime_config_getter),
    }]
    if payload.get("failover_enabled"):
        f_prov = str(payload.get("failover_provider") or "groq").lower()
        f_key = resolve_api_key(f_prov, payload.get("failover_api_key"), settings_getter, runtime_config_getter)
        if f_key:
            targets.append({
                "role": "failover",
                "provider": f_prov,
                "model": str(payload.get("failover_model") or "llama-3.3-70b-versatile"),
                "base_url": str(payload.get("failover_base_url") or DEFAULT_URLS.get(f_prov, "")),
                "api_key": f_key,
            })
    return targets


async def stream_openai_compatible_sse(
    *,
    payload: Dict[str, Any],
    messages: list[Dict[str, str]],
    ctx_breakdown: Dict[str, Any],
    max_tokens: int,
    feed_fn: Callable[[str], str],
    flush_fn: Callable[[], str],
    done_extras_fn: Optional[Callable[[], Dict[str, Any]]] = None,
    redaction_count_fn: Optional[Callable[[], int]] = None,
    settings_getter: Callable[[], Any] = get_settings,
    runtime_config_getter: Callable[[], Any] = current_runtime_config,
) -> AsyncIterator[str]:
    targets = build_failover_targets(payload, settings_getter, runtime_config_getter)
    last_err = "Không có API Key khả dụng cho nhà cung cấp AI đã chọn."
    for idx, tgt in enumerate(targets):
        if not tgt["api_key"]:
            last_err = f"Chưa cấu hình API Key cho provider '{tgt['provider']}'."
            continue
        emitted_any, emitted_parts, provider_usage, finish_reason, ttft_ms, t0 = False, [], None, "stop", None, perf_counter()
        try:
            client = get_pooled_client(tgt["provider"], tgt["base_url"], tgt["api_key"], float(payload.get("timeout_seconds") or 30))
            kwargs: Dict[str, Any] = {
                "model": tgt["model"],
                "messages": messages,
                "temperature": float(payload.get("temperature") if payload.get("temperature") is not None else 0.3),
                "max_tokens": max_tokens,
                "stream": True,
            }
            eb = extra_body(tgt["base_url"], bool(payload.get("enable_thinking", False)))
            if eb:
                kwargs["extra_body"] = eb
            stream = await open_usage_stream(client, kwargs)
            yield f"data: {json.dumps({'type': 'meta', 'provider': tgt['provider'], 'model': tgt['model'], 'failover': idx > 0}, ensure_ascii=False)}\n\n"
            async for chunk in stream:
                u = extract_usage_from_chunk(chunk)
                if u:
                    provider_usage = u
                if getattr(chunk, "choices", None):
                    fr = getattr(chunk.choices[0], "finish_reason", None)
                    if fr:
                        finish_reason = str(fr)
                    delta = chunk.choices[0].delta.content if chunk.choices[0].delta else None
                else:
                    delta = None
                if delta:
                    emitted_any = True
                    if ttft_ms is None:
                        ttft_ms = (perf_counter() - t0) * 1000.0
                    safe_out = feed_fn(delta)
                    if safe_out:
                        emitted_parts.append(safe_out)
                        yield f"data: {json.dumps({'type': 'token', 'content': safe_out}, ensure_ascii=False)}\n\n"
            tail = flush_fn()
            if tail:
                emitted_parts.append(tail)
                yield f"data: {json.dumps({'type': 'token', 'content': tail}, ensure_ascii=False)}\n\n"
            redact_count = redaction_count_fn() if redaction_count_fn else 0
            tele = finalize_stream_telemetry(t0, ttft_ms, provider_usage, "".join(emitted_parts), ctx_breakdown, finish_reason, redact_count)
            done_payload: Dict[str, Any] = {"type": "done", "provider": tgt["provider"], "model": tgt["model"], "failover": idx > 0, **tele}
            if done_extras_fn:
                done_payload.update(done_extras_fn())
            yield f"data: {json.dumps(done_payload, ensure_ascii=False)}\n\n"
            return
        except Exception as exc:
            last_err = f"{tgt['provider']}/{tgt['model']}: {str(exc)[:220]}"
            if emitted_any:
                yield f"data: {json.dumps({'type': 'error', 'detail': last_err}, ensure_ascii=False)}\n\n"
                return
    yield f"data: {json.dumps({'type': 'error', 'detail': last_err}, ensure_ascii=False)}\n\n"
