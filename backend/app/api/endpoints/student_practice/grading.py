"""Nộp và chấm Listening/Reading theo đáp án (SD-04, BR-14, BR-03)."""
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel

from app.api.responses import ok
from app.core.learning_profile_redis_cache import invalidate_user_profile_redis
from app.core.security import User, get_optional_user
from app.services.learning_profile.common import _cache
from app.services.listening_reading.lr_grading_service import submit_lr
from app.services.practice.practice_attempt_lifecycle import get_owned_attempt

router = APIRouter()


class SubmitAnswersRequest(BaseModel):
    answers: Dict[str, Any]  # question_id hoặc số câu -> câu trả lời
    time_spent_sec: Optional[int] = None
    parts: Optional[List[int]] = None


@router.post("/attempts/{attempt_id}/submit")
async def submit_reading_listening_answers(attempt_id: str, req: SubmitAnswersRequest,
                                           request: Request,
                                           current_user: Optional[User] = Depends(get_optional_user)):
    """Nộp bài Reading/Listening; chấm ngay, band chỉ khi đủ 40 câu."""
    if not current_user:
        raise HTTPException(status_code=401, detail="Vui lòng đăng nhập để nộp bài")
    attempt = await run_in_threadpool(get_owned_attempt, attempt_id, current_user.id)          # chỉ chủ bài được nộp
    if not attempt:
        raise HTTPException(status_code=404, detail="Phiên làm bài không tồn tại")
    if attempt["skill"] not in ("reading", "listening"):
        raise HTTPException(status_code=400, detail="Chức năng này chỉ áp dụng cho Reading và Listening")
    data = await run_in_threadpool(submit_lr, attempt, req.answers, req.parts, req.time_spent_sec)
    # Dashboard xem ngay sau khi nộp phải thấy band mới (spec 005 SC-005)
    _cache.pop(f"overview_{current_user.id}", None)
    _cache.pop(f"practice_{current_user.id}", None)
    await invalidate_user_profile_redis(getattr(request.app.state, "redis", None), str(current_user.id))
    return ok(data, message="Nộp bài và chấm điểm thành công")
