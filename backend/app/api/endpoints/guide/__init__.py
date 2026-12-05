"""Core API endpoints for MoonBot · Hướng dẫn (Site Guide): grounded SSE stream + CSAT feedback."""
import json
import re
import uuid
from typing import Any, AsyncIterator, Dict, List, Optional

import httpx
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import Response, StreamingResponse
from pydantic import BaseModel, Field

from app.core.security import User, get_current_active_user
from app.services.guide.guide_config_store import (
    extract_public_guide_config,
    get_guide_config_with_redis,
)
from app.services.guide.guide_kb_builder import build_guide_knowledge
from app.services.guide.guide_quota_and_cache import (
    acquire_guide_lock,
    consume_guide_quota,
    release_guide_lock,
)
from app.services.guide.mascot_library_store import load_mascot_bytes
from app.services.tutor.tutor_config_store import get_tutor_config_cached
from app.services.tutor.tutor_secrets_store import get_tutor_secret_overrides
from app.services.tutor.tutor_stream_proxy import ai_engine_base_url, ai_engine_headers
from app.services.tutor.tutor_telemetry_store import (
    record_llm_feedback_telemetry,
    record_llm_turn_telemetry,
)

router = APIRouter()

_TAB_QUERY_RE = re.compile(r"^\?tab=[a-z0-9_-]{1,32}$", re.IGNORECASE)


class GuideHistoryItem(BaseModel):
    role: str
    content: str = Field(..., max_length=1000)


class GuideStreamBody(BaseModel):
    current_path: str = Field(default="/learning-profile", max_length=200)
    message: str = Field(..., min_length=1, max_length=1000)
    history: List[GuideHistoryItem] = Field(default_factory=list)
    portal_context: Optional[str] = None


class GuideFeedbackBody(BaseModel):
    message_id: str = Field(..., min_length=1, max_length=100)
    rating: str = Field(..., pattern="^(up|down)$")


def resolve_effective_guide_role(user_role: str, portal_context: Optional[str]) -> str:
    """Enforce least-privilege guide role from server JWT role (never trust unprivileged client escalation)."""
    r = str(user_role or "learner").lower()
    ctx = str(portal_context or "").lower()
    if r == "admin":
        return ctx if ctx in ("student", "expert", "admin") else "admin"
    if r == "expert":
        return "student" if ctx == "student" else "expert"
    return "student"


def validate_guide_actions(
    actions: Any,
    allowed_routes: List[str],
    allowed_targets: List[str],
    allowed_tours: List[str],
) -> List[Dict[str, str]]:
    """Server-side defense-in-depth re-validation of action pills returned by AI Engine."""
    if not isinstance(actions, list):
        return []
    route_set = {str(x).split("?")[0] for x in allowed_routes}
    target_set = set(allowed_targets)
    tour_set = set(allowed_tours)
    safe: List[Dict[str, str]] = []
    seen: set[tuple[str, str]] = set()
    for item in actions:
        if not isinstance(item, dict) or len(safe) >= 3:
            continue
        kind = str(item.get("type") or "").lower()
        tid = str(item.get("id") or "").strip()
        label = re.sub(r"[<>\"'`]", "", str(item.get("label") or "")).strip()[:60]
        if not tid or not label:
            continue
        if kind == "nav":
            if "?" in tid:
                base, q = tid.split("?", 1)
                if base not in route_set or not _TAB_QUERY_RE.match("?" + q):
                    continue
            elif tid not in route_set:
                continue
        elif kind == "spotlight" and tid not in target_set:
            continue
        elif kind == "tour" and tid not in tour_set:
            continue
        elif kind not in ("nav", "spotlight", "tour"):
            continue
        if (kind, tid) in seen:
            continue
        seen.add((kind, tid))
        safe.append({"type": kind, "id": tid, "label": label})
    return safe


async def _proxy_guide_sse(
    redis: Any,
    uid: str,
    guide_role: str,
    kb: Dict[str, Any],
    cfg: Dict[str, Any],
    guide_cfg: Dict[str, Any],
    body: GuideStreamBody,
    msg_clean: str,
    quota: Dict[str, Any],
) -> AsyncIterator[str]:
    overrides = get_tutor_secret_overrides()
    payload = {
        "role": guide_role,
        "current_path": body.current_path[:200],
        "message": msg_clean,
        "history": [{"role": m.role, "content": m.content[:450]} for m in body.history[-6:] if m.role in ("user", "assistant")],
        "kb_markdown": kb["kb_markdown"],
        "allowed_routes": kb["allowed_routes"],
        "allowed_targets": kb["allowed_targets"],
        "allowed_tours": kb["allowed_tours"],
        "language": "vi",
        "max_response_words": int(guide_cfg.get("max_response_words") or 160),
        "custom_system_instructions": str(guide_cfg.get("custom_system_instructions") or ""),
        "primary_provider": cfg["primary_provider"],
        "primary_model": cfg["primary_model"],
        "primary_base_url": cfg["primary_base_url"],
        "primary_api_key": overrides.get(cfg["primary_provider"]),
        "enable_thinking": cfg["enable_thinking"],
        "failover_enabled": cfg["failover_enabled"],
        "failover_provider": cfg["failover_provider"],
        "failover_model": cfg["failover_model"],
        "failover_base_url": cfg["failover_base_url"],
        "failover_api_key": overrides.get(cfg["failover_provider"]),
        "temperature": 0.25,
        "max_output_tokens": int(cfg.get("max_output_tokens") or 420),
        "timeout_seconds": int(cfg.get("timeout_seconds") or 30),
    }

    full_parts: list[str] = []
    meta = {"provider": cfg["primary_provider"], "model": cfg["primary_model"], "failover_used": False}
    done_telemetry: Dict[str, Any] = {}
    raw_actions: Any = []

    try:
        timeout = httpx.Timeout(connect=10.0, read=float(cfg.get("timeout_seconds") or 30) + 15.0, write=15.0, pool=10.0)
        async with httpx.AsyncClient(timeout=timeout) as client:
            async with client.stream("POST", f"{ai_engine_base_url()}/guide/stream", json=payload, headers=ai_engine_headers()) as resp:
                if resp.status_code != 200:
                    yield f"event: error\ndata: {json.dumps({'detail': 'AI Engine đang bận, vui lòng thử lại'}, ensure_ascii=False)}\n\n"
                    return
                async for line in resp.aiter_lines():
                    if not line.startswith("data:"):
                        continue
                    data = json.loads(line[5:].strip())
                    ev_type = data.get("type")
                    if ev_type in ("token", "delta"):
                        txt = data.get("content") or data.get("text") or ""
                        if txt:
                            full_parts.append(txt)
                            yield f"event: delta\ndata: {json.dumps({'text': txt}, ensure_ascii=False)}\n\n"
                    elif ev_type == "meta":
                        meta["provider"] = data.get("provider", meta["provider"])
                        meta["model"] = data.get("model", meta["model"])
                        meta["failover_used"] = bool(data.get("failover", False))
                    elif ev_type == "done":
                        meta["provider"] = data.get("provider", meta["provider"])
                        meta["model"] = data.get("model", meta["model"])
                        meta["failover_used"] = bool(data.get("failover", meta["failover_used"]))
                        raw_actions = data.get("actions") or []
                        done_telemetry = data
                    elif ev_type == "error":
                        yield f"event: error\ndata: {json.dumps({'detail': data.get('detail', 'AI Engine gặp lỗi')}, ensure_ascii=False)}\n\n"
                        return

        reply_text = "".join(full_parts).strip()
        if not reply_text:
            yield f"event: error\ndata: {json.dumps({'detail': 'MoonBot chưa nhận được phản hồi, vui lòng thử lại'}, ensure_ascii=False)}\n\n"
            return

        safe_actions = validate_guide_actions(
            raw_actions, kb["allowed_routes"], kb["allowed_targets"], kb["allowed_tours"]
        )
        msg_id = str(uuid.uuid4())[:12]
        await record_llm_turn_telemetry(redis, namespace="guide", data={
            **done_telemetry,
            **meta,
            "message_id": msg_id,
            "skill": "guide",
            "test_id": f"guide:{guide_role}",
            "test_title": body.current_path[:60],
            "hint_tier": 2,
            "unlocked": False,
            "cached": False,
            "question_preview": msg_clean[:100],
            "answer_preview": reply_text[:160],
        })
        yield f"event: done\ndata: {json.dumps({'message_id': msg_id, 'actions': safe_actions, 'quota': quota, **meta}, ensure_ascii=False)}\n\n"
    except Exception:
        yield f"event: error\ndata: {json.dumps({'detail': 'Kết nối MoonBot bị gián đoạn, vui lòng thử lại'}, ensure_ascii=False)}\n\n"
    finally:
        await release_guide_lock(redis, uid)


@router.get("/config")
async def get_public_guide_config(
    request: Request,
    response: Response,
    current_user: User = Depends(get_current_active_user),
):
    """Public UI settings for MoonGuide AI (bot name, badge, mascot URL, quick prompts)."""
    g_cfg = await get_guide_config_with_redis(getattr(request.app.state, "redis", None))
    response.headers["Cache-Control"] = "no-store"
    return {"meta": {"code": 200, "message": "OK"}, "data": extract_public_guide_config(g_cfg)}


@router.get("/mascots/{mascot_id}.json")
def get_custom_mascot_json(mascot_id: str):
    """Serve validated custom Lottie JSON from Core API origin (100% CSP connect-src compliant)."""
    raw = load_mascot_bytes(mascot_id)
    if raw is None:
        raise HTTPException(status_code=404, detail="Không tìm thấy nhân vật Lottie")
    return Response(
        content=raw,
        media_type="application/json",
        headers={"Cache-Control": "public, max-age=86400"},
    )


@router.post("/stream")
async def stream_site_guide(body: GuideStreamBody, request: Request, current_user: User = Depends(get_current_active_user)):
    uid = str(current_user.id)
    msg_clean = body.message.strip()
    if not msg_clean:
        raise HTTPException(status_code=400, detail="Câu hỏi không được để trống")

    g_cfg = await get_guide_config_with_redis(getattr(request.app.state, "redis", None))
    guide_role = resolve_effective_guide_role(current_user.role, body.portal_context)
    if not g_cfg.get("enabled", True) or guide_role not in (g_cfg.get("enabled_roles") or []):
        raise HTTPException(status_code=403, detail="Quản trị viên hiện đang tắt Trợ lý Hướng dẫn cho vai trò này")

    redis = getattr(request.app.state, "redis", None)
    if not await acquire_guide_lock(redis, uid):
        raise HTTPException(status_code=429, detail="MoonBot đang trả lời câu trước của bạn, vui lòng đợi vài giây")
    hourly_limit = int(g_cfg.get("hourly_quota") or 30)
    allowed, quota = await consume_guide_quota(redis, uid, hourly_limit=hourly_limit)
    if not allowed:
        await release_guide_lock(redis, uid)
        raise HTTPException(status_code=429, detail=f"Bạn đã dùng hết {hourly_limit} lượt hỏi Trợ lý Hướng dẫn trong giờ này")

    kb = build_guide_knowledge(guide_role)
    cfg = get_tutor_config_cached()

    return StreamingResponse(
        _proxy_guide_sse(redis, uid, guide_role, kb, cfg, g_cfg, body, msg_clean, quota),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@router.post("/feedback")
async def submit_guide_feedback(body: GuideFeedbackBody, request: Request, current_user: User = Depends(get_current_active_user)):
    redis = getattr(request.app.state, "redis", None)
    await record_llm_feedback_telemetry(redis, message_id=body.message_id, rating=body.rating, namespace="guide")
    return {"meta": {"code": 200, "message": "Cảm ơn đánh giá của bạn"}, "data": {"updated": True}}
