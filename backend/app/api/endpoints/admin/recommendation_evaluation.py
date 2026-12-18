"""Endpoint Admin đọc báo cáo Đánh giá gợi ý & cá nhân hoá 4 tầng (chỉ đọc, cache Redis 60s)."""
import json
from typing import Any, Callable

from fastapi import APIRouter, Depends, Query, Request
from fastapi.concurrency import run_in_threadpool

from app.api.responses import ok
from app.core.security import User, require_admin
from app.services.recommendation_evaluation import (
    get_experiments,
    get_funnel,
    get_overview,
    get_personalization,
)

router = APIRouter()
CACHE_TTL_SECONDS = 60


async def _cached_response(request: Request, cache_key: str, fn: Callable[[], dict[str, Any]]) -> dict[str, Any]:
    redis = getattr(request.app.state, "redis", None)
    if redis is not None:
        try:
            raw = await redis.get(cache_key)
            if raw:
                return json.loads(raw)
        except Exception:
            pass
    envelope = ok(await run_in_threadpool(fn))
    if redis is not None:
        try:
            await redis.setex(cache_key, CACHE_TTL_SECONDS, json.dumps(envelope, ensure_ascii=False))
        except Exception:
            pass
    return envelope


@router.get("/recommendation-evaluation/overview")
async def get_recommendation_evaluation_overview(
    request: Request,
    days: int = Query(30),
    current_user: User = Depends(require_admin),
):
    """Tổng quan 4 tầng: cờ, thực nghiệm đang chạy, số đếm và snapshot Tầng 1-2 & kiểm chứng Tầng 3-4."""
    return await _cached_response(request, f"admin:rec-eval:v1:overview:{days}", lambda: get_overview(days))


@router.get("/recommendation-evaluation/funnel")
async def get_recommendation_evaluation_funnel(
    request: Request,
    days: int = Query(30),
    engine: str = Query("all", description="all | next_step | roadmap"),
    current_user: User = Depends(require_admin),
):
    """Phễu hành vi Tầng 3: start_and_keep_24h, valid_completion, follow_7d, retention_7d, rank & chuỗi ngày."""
    key = f"admin:rec-eval:v1:{'funnel' if engine == 'all' else f'funnel_{engine}'}:{days}"
    return await _cached_response(request, key, lambda: get_funnel(days, engine))


@router.get("/recommendation-evaluation/experiments")
async def get_recommendation_evaluation_experiments(
    request: Request,
    days: int = Query(30),
    current_user: User = Depends(require_admin),
):
    """Tình trạng đồng thuận, phân bổ nhánh và kiểm tra SRM cho Tầng 4."""
    return await _cached_response(request, f"admin:rec-eval:v1:experiments:{days}", lambda: get_experiments(days))


@router.get("/recommendation-evaluation/personalization")
async def get_recommendation_evaluation_personalization(
    request: Request,
    days: int = Query(30),
    current_user: User = Depends(require_admin),
):
    """Phân bố kỹ năng ưu tiên, top dạng yếu, độ đa dạng danh sách và lịch sử đổi mục tiêu."""
    return await _cached_response(request, f"admin:rec-eval:v1:personalization:{days}", lambda: get_personalization(days))
