"""Lịch sử làm bài, learning profile (dashboard) và mục tiêu của Learner (UC-05, UC-06, UC-11)."""
from typing import Literal, Optional

from fastapi import APIRouter, Depends, Query, Request
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel, Field

from app.api.responses import ok
from app.core.learning_profile_redis_cache import (
    get_or_load_user_profile,
    invalidate_user_profile_redis,
)
from app.core.security import User, get_current_active_user
from app.services.learner_journey.next_step_builder import compute_next_step
from app.services.learning_profile.common import _cache
from app.services.learning_profile.common import invalidate_user_profile_cache
from app.services.learning_profile.equipped_badge_service import equip_learner_badge
from app.services.learning_profile.gamification_state_store import update_study_plan
from app.services.learning_profile.streak_summary_service import claim_streak_repair, get_streak_summary
from app.services.learning_profile.learning_profile_aggregator import (
    compute_learning_profile_overview,
    compute_learning_profile_test_practice,
)
from app.services.practice.learner_profile_store import save_goals
from app.services.practice.practice_history import discard_attempt, list_history
from app.services.recommendation_tracking import get_consent_status, update_consent

router = APIRouter()


class GoalUpdateRequest(BaseModel):
    target_overall: Optional[float] = Field(default=None, ge=4.0, le=9.0)
    target_listening: Optional[float] = Field(default=None, ge=4.0, le=9.0)
    target_reading: Optional[float] = Field(default=None, ge=4.0, le=9.0)
    target_writing: Optional[float] = Field(default=None, ge=4.0, le=9.0)
    target_speaking: Optional[float] = Field(default=None, ge=4.0, le=9.0)
    test_date: Optional[str] = Field(default=None, max_length=20)


def _drop_profile_cache(user_id: str) -> None:
    invalidate_user_profile_cache(user_id)


@router.get("/history")
def get_student_history(page: int = Query(1, ge=1), limit: int = Query(10, ge=1, le=50),
                        skill: Optional[str] = None, status: Optional[str] = None,
                        current_user: User = Depends(get_current_active_user)):
    """Lịch sử các lần làm bài (band = kết quả chính thức), phân trang."""
    return ok(list_history(current_user.id, page, limit, skill, status))


@router.delete("/history/{attempt_id}")
async def delete_student_attempt(attempt_id: str, request: Request, current_user: User = Depends(get_current_active_user)):
    """Luyện tập đang dở: xoá hẳn. Thi thử đang dở (thoát phòng thi): abandoned. Bài đã nộp: 409."""
    outcome = await run_in_threadpool(discard_attempt, current_user.id, attempt_id)
    _drop_profile_cache(current_user.id)
    await invalidate_user_profile_redis(getattr(request.app.state, "redis", None), current_user.id)
    message = "Đã xoá bài luyện tập làm dở" if outcome == "deleted" else "Đã ghi nhận bỏ dở bài thi thử"
    return ok({"outcome": outcome}, message=message)


@router.get("/learning-profile")
async def get_student_learning_profile(request: Request, current_user: User = Depends(get_current_active_user)):
    """KPIs, mục tiêu, Radar, Donut, Heatmap của hồ sơ năng lực."""
    data = await get_or_load_user_profile(
        getattr(request.app.state, "redis", None),
        current_user.id,
        "overview",
        lambda: compute_learning_profile_overview(current_user.id),
        ttl_seconds=45,
    )
    return ok(data)


@router.get("/learning-profile/next-step")
async def get_learning_profile_next_step(request: Request, current_user: User = Depends(get_current_active_user)):
    """Thẻ "Bước tiếp theo" (BR-17, ADR-23): kỹ năng ưu tiên, điểm yếu, ≤ 3 gợi ý."""
    data = await get_or_load_user_profile(
        getattr(request.app.state, "redis", None),
        current_user.id,
        "next-step",
        lambda: compute_next_step(current_user.id),
        ttl_seconds=45,
    )
    return ok(data)


@router.get("/learning-profile/test-practice")
async def get_learning_profile_test_practice(request: Request, current_user: User = Depends(get_current_active_user)):
    """Tab Test Practice: điểm 4 kỹ năng, biểu đồ 30 bài, dạng bài, lịch sử."""
    data = await get_or_load_user_profile(
        getattr(request.app.state, "redis", None),
        current_user.id,
        "test-practice",
        lambda: compute_learning_profile_test_practice(current_user.id),
        ttl_seconds=45,
    )
    return ok(data)


@router.put("/learning-profile/goals")
async def update_student_goals(req: GoalUpdateRequest, request: Request, current_user: User = Depends(get_current_active_user)):
    """Cập nhật band mục tiêu và ngày thi dự kiến (baseline đầu vào chỉ đo từ dữ liệu)."""
    payload = {f: getattr(req, f) for f in ("target_overall", "target_listening", "target_reading",
                                            "target_writing", "target_speaking", "test_date")
               if getattr(req, f) is not None}
    saved = await run_in_threadpool(save_goals, current_user.id, payload)
    _drop_profile_cache(current_user.id)
    await invalidate_user_profile_redis(getattr(request.app.state, "redis", None), current_user.id)
    return ok(saved, message="Cập nhật mục tiêu thành công")


class StudyPlanUpdateRequest(BaseModel):
    weekly_goal_days: Optional[int] = Field(default=None, ge=3, le=7)
    reminder_enabled: Optional[bool] = None


@router.get("/learning-profile/streak-summary")
async def get_student_streak_summary(request: Request, current_user: User = Depends(get_current_active_user)):
    """Endpoint siêu nhẹ cho Header Streak Pill trên mọi trang Học viên (cache 60s)."""
    data = await get_or_load_user_profile(
        getattr(request.app.state, "redis", None),
        current_user.id,
        "streak-summary",
        lambda: get_streak_summary(current_user.id),
        ttl_seconds=60,
    )
    return ok(data)


@router.put("/learning-profile/study-plan")
async def update_student_study_plan(req: StudyPlanUpdateRequest, request: Request, current_user: User = Depends(get_current_active_user)):
    """Cập nhật mục tiêu tuần (3/5/7 buổi) và công tắc nhắc giữ chuỗi 20:00 GMT+7 (FR-57)."""
    saved = await run_in_threadpool(update_study_plan, current_user.id, req.weekly_goal_days, req.reminder_enabled)
    _drop_profile_cache(current_user.id)
    await invalidate_user_profile_redis(getattr(request.app.state, "redis", None), current_user.id)
    return ok(saved, message="Đã lưu kế hoạch học tập tuần")


@router.post("/learning-profile/streak/repair")
async def repair_student_streak(request: Request, current_user: User = Depends(get_current_active_user)):
    """Khôi phục chuỗi >= 5 ngày bị đứt trong cửa sổ 48h sau khi hoàn thành nhiệm vụ 2x (UC-47, BR-34)."""
    res = await run_in_threadpool(claim_streak_repair, current_user.id)
    _drop_profile_cache(current_user.id)
    await invalidate_user_profile_redis(getattr(request.app.state, "redis", None), current_user.id)
    return ok(res, message="Khôi phục chuỗi học thành công!")


class EquippedBadgeUpdateRequest(BaseModel):
    badge_id: Optional[str] = Field(default=None, max_length=40)


@router.put("/learning-profile/equipped-badge")
async def update_student_equipped_badge(req: EquippedBadgeUpdateRequest, request: Request, current_user: User = Depends(get_current_active_user)):
    """Ghim 1 huy hiệu đã mở khóa cạnh tên (hoặc truyền null/'none' để ẩn)."""
    saved = await run_in_threadpool(equip_learner_badge, current_user.id, req.badge_id)
    _drop_profile_cache(current_user.id)
    await invalidate_user_profile_redis(getattr(request.app.state, "redis", None), current_user.id)
    msg = (
        "Đã ẩn huy hiệu cạnh tên"
        if saved["equipped_badge"] is None
        else f"Đã ghim huy hiệu: {saved['equipped_badge']['title']}"
    )
    return ok(saved, message=msg)


class ResearchConsentRequest(BaseModel):
    action: Literal["accept", "withdraw"]
    consent_version: str = Field(min_length=1, max_length=20)


@router.get("/learning-profile/research-consent")
async def get_student_research_consent(current_user: User = Depends(get_current_active_user)):
    """Trạng thái đồng ý tham gia nghiên cứu cải tiến lộ trình (không lộ nhánh arm)."""
    data = await run_in_threadpool(get_consent_status, current_user.id)
    return ok(data)


@router.post("/learning-profile/research-consent")
async def update_student_research_consent(
    req: ResearchConsentRequest,
    request: Request,
    current_user: User = Depends(get_current_active_user),
):
    """Lưu đồng ý hoặc rút lui nghiên cứu và xoá ngay cache hồ sơ năng lực của learner."""
    saved = await run_in_threadpool(update_consent, current_user.id, req.action, req.consent_version)
    _drop_profile_cache(current_user.id)
    await invalidate_user_profile_redis(getattr(request.app.state, "redis", None), current_user.id)
    return ok(saved)
