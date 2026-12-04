"""FastAPI Router for MoonBot · Hướng dẫn (Site Guide) on AI Engine (:8001)."""
from typing import Dict, List, Literal, Optional

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from engine_auth import require_engine_secret
from services.guide_action_filter import _GuideActionStreamFilter
from services.guide_prompts import build_guide_messages
from services.llm_sse_transport import stream_openai_compatible_sse
from services.tutor_stream_telemetry import estimate_context_breakdown

router = APIRouter(prefix="/guide", tags=["AI Site Guide"])


class GuideStreamRequest(BaseModel):
    role: Literal["student", "expert", "admin"] = "student"
    current_path: str = Field(default="/learning-profile", max_length=200)
    message: str = Field(..., min_length=1, max_length=1000)
    history: List[Dict[str, str]] = Field(default_factory=list)
    kb_markdown: str = Field(default="", max_length=10000)
    allowed_routes: List[str] = Field(default_factory=list)
    allowed_targets: List[str] = Field(default_factory=list)
    allowed_tours: List[str] = Field(default_factory=list)
    language: str = "vi"
    max_response_words: int = 160
    custom_system_instructions: str = Field(default="", max_length=1200)
    primary_provider: str = "qwen"
    primary_model: str = "qwen-flash"
    primary_base_url: Optional[str] = None
    primary_api_key: Optional[str] = None
    enable_thinking: bool = False
    failover_enabled: bool = True
    failover_provider: str = "groq"
    failover_model: str = "llama-3.3-70b-versatile"
    failover_base_url: Optional[str] = None
    failover_api_key: Optional[str] = None
    temperature: float = 0.25
    max_output_tokens: int = 420
    timeout_seconds: int = 30


async def _stream_guide_sse(payload: Dict) -> StreamingResponse:
    messages = build_guide_messages(payload)
    ctx_breakdown = estimate_context_breakdown(messages, payload)
    action_filter = _GuideActionStreamFilter(
        allowed_routes=payload.get("allowed_routes") or [],
        allowed_targets=payload.get("allowed_targets") or [],
        allowed_tours=payload.get("allowed_tours") or [],
    )
    gen = stream_openai_compatible_sse(
        payload=payload,
        messages=messages,
        ctx_breakdown=ctx_breakdown,
        max_tokens=int(payload.get("max_output_tokens") or 420),
        feed_fn=action_filter.feed,
        flush_fn=action_filter.flush,
        done_extras_fn=lambda: {"actions": action_filter.actions},
    )
    return StreamingResponse(
        gen,
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@router.post("/stream", dependencies=[Depends(require_engine_secret)])
async def guide_stream(req: GuideStreamRequest):
    return await _stream_guide_sse(req.model_dump())
