"""Hồ sơ, mục tiêu và tiến độ của người dùng hiện tại (UC-04, UC-05, FR-06/07)."""
from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.concurrency import run_in_threadpool

from app.api.responses import ok
from app.core.learning_profile_redis_cache import invalidate_user_profile_redis
from app.core.security import User, get_current_active_user
from app.schemas.user import (
    GuidePreferencesResponse,
    GuidePreferencesUpdate,
    LearnerGoalResponse,
    LearnerGoalUpdate,
    UserProfileResponse,
    UserProgressResponse,
    UserUpdate,
)
from app.services.learning_profile.common import invalidate_user_profile_cache
from app.services.practice import learner_profile_store as profiles

router = APIRouter()


@router.get("/me", response_model=UserProfileResponse)
def get_my_profile(current_user: User = Depends(get_current_active_user)):
    """Hồ sơ cá nhân của người dùng hiện tại (Learner, Expert hoặc Admin)."""
    profile = profiles.get_profile(current_user.id)
    if not profile:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    return UserProfileResponse(**profile)


@router.put("/me")
def update_my_profile(profile: UserUpdate, current_user: User = Depends(get_current_active_user)):
    """Cập nhật họ tên, ảnh đại diện, đồng ý ghi âm (FR-38, NFR-07 — Nghị định 13/2023/NĐ-CP)."""
    data = profiles.update_profile(current_user.id, profile.full_name, profile.avatar_url, profile.voice_consent)
    return ok(data, message="Profile updated successfully")


@router.post("/me/voice-consent")
def give_voice_consent(current_user: User = Depends(get_current_active_user)):
    """Learner đồng ý ghi âm trước lần ghi đầu tiên (UC-35); thời điểm đồng ý là bằng chứng."""
    data = profiles.update_profile(current_user.id, None, None, True)
    return ok(data, message="Đã ghi nhận đồng ý ghi âm")


@router.post("/me/activate")
def activate_my_account(current_user: User = Depends(get_current_active_user)):
    """Giữ cho frontend cũ: tài khoản được kích hoạt bởi Supabase Auth (xác minh email / link mời)."""
    return ok(message="Tài khoản đã được kích hoạt thành công")


@router.get("/me/goals")
def get_my_goals(current_user: User = Depends(get_current_active_user)):
    """Mục tiêu IELTS và ngày thi dự kiến của học viên (UC-05, FR-06)."""
    goals = profiles.get_goals(current_user.id)
    if goals is None:
        return ok(None, message="No goals set yet")
    return ok(LearnerGoalResponse(**goals).dict(), message="Success")


@router.put("/me/goals")
async def update_my_goals(goals: LearnerGoalUpdate, request: Request, current_user: User = Depends(get_current_active_user)):
    """Band mục tiêu tổng, từng kỹ năng (0–9, bước 0.5 — BR-01) và ngày thi (UC-05)."""
    goal_dict = goals.dict(exclude_unset=True)
    if goal_dict.get("test_date"):
        goal_dict["test_date"] = goal_dict["test_date"].isoformat()
    data = await run_in_threadpool(profiles.save_goals, current_user.id, goal_dict)
    # Xoá cả cache RAM lẫn Redis của hồ sơ học tập (giống PUT /learning-profile/goals), không thì
    # trang Hồ sơ học tập còn hiện mục tiêu/ngày thi cũ tới khi cache Redis hết hạn
    invalidate_user_profile_cache(current_user.id)
    await invalidate_user_profile_redis(getattr(request.app.state, "redis", None), current_user.id)
    return ok(data, message="Goals updated successfully")


@router.get("/me/progress")
def get_my_progress(current_user: User = Depends(get_current_active_user)):
    """Thống kê Writing: số bài đã nộp, band trung bình / cao nhất theo kết quả chính thức."""
    data = UserProgressResponse(**profiles.writing_progress(current_user.id)).dict()
    return ok(data, message="Success")


@router.get("/me/guide-preferences")
def get_my_guide_preferences(current_user: User = Depends(get_current_active_user)):
    """Đọc tùy chọn đồng bộ MoonBot Hướng dẫn của người dùng."""
    prefs = profiles.get_guide_preferences(current_user.id)
    return ok(GuidePreferencesResponse(**prefs).dict(), message="Success")


@router.patch("/me/guide-preferences")
def patch_my_guide_preferences(body: GuidePreferencesUpdate, current_user: User = Depends(get_current_active_user)):
    """Lưu đồng bộ tiến độ tour và chế độ Soi luật của người dùng qua Core API."""
    patch = body.dict(exclude_unset=True)
    updated = profiles.update_guide_preferences(current_user.id, patch)
    return ok(GuidePreferencesResponse(**updated).dict(), message="Guide preferences updated")
