"""Quick Placement Diagnostic Endpoints for Learners."""
from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from app.core.security import User, get_current_active_user
from app.services.learning_profile.placement_service import (
    get_placement_status,
    start_placement_session,
    submit_placement_session,
)

router = APIRouter()


class PlacementSubmitRequest(BaseModel):
    listening_answers: Dict[str, Any] = Field(default_factory=dict)
    reading_answers: Dict[str, Any] = Field(default_factory=dict)
    time_spent_sec: Optional[int] = Field(default=None, ge=0, le=7200)


@router.get("/placement/status")
def read_placement_status(current_user: User = Depends(get_current_active_user)):
    """Trạng thái Placement Test, cooldown và baseline đã xác thực của Học viên."""
    return {"meta": {"code": 200}, "data": get_placement_status(current_user.id)}


@router.post("/placement/start")
def create_placement_session(current_user: User = Depends(get_current_active_user)):
    """Khởi tạo Quick Placement (~10 câu Listening + ~13 câu Reading, không lộ đáp án)."""
    return {"meta": {"code": 200, "message": "Khởi tạo bài kiểm tra đầu vào thành công"}, "data": start_placement_session(current_user.id)}


@router.post("/placement/{session_id}/submit")
def finish_placement_session(
    session_id: str,
    req: PlacementSubmitRequest,
    current_user: User = Depends(get_current_active_user),
):
    """Nộp bài Placement Test, chấm tức thì bằng đáp án + Rasch IRT và chốt Verified Baseline."""
    data = submit_placement_session(
        current_user.id,
        session_id,
        req.listening_answers,
        req.reading_answers,
        req.time_spent_sec,
    )
    return {"meta": {"code": 200, "message": "Đã hoàn thành kiểm tra đầu vào và cập nhật Baseline"}, "data": data}
