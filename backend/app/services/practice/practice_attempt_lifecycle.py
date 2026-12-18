"""
Vòng đời attempt dùng chung cho mọi kỹ năng (ST_attempt, UC-07/08).

- start_attempt: chỉ Learner; đề phải published và cho phép mode; đang có attempt dở
  của đề này thì làm tiếp (UC-08 E3). Mock theo test_id chỉ để làm tiếp: bài Mock mới do
  mock_attempt_draw chọn đề ngẫu nhiên, deadline do server đặt (FR-10).
- get_owned_attempt: không phải chủ → None (API trả 404, không lộ sự tồn tại).
- past_deadline: quá deadline + 30 s (BR-07). Nộp lúc đó không bị từ chối: bài được chấm bằng phần đã lưu
  trên server trước hạn, không nhận nội dung client gửi kèm (BR-21, spec 004).
- require_submitted: chỉ lần nộp đầu rời được in_progress (UC-08 E1).
"""
from datetime import datetime, timedelta, timezone
from typing import Any, Optional

from app.core.domain_errors import AuthenticationRequiredError, ConflictError, ForbiddenError, InternalFailureError, InvalidRequestError, NotFoundError

from app.db.supabase import db
from app.services.recommendation_tracking import attach_rec_to_open_attempt, resolve_rec_attribution

LATE_GRACE_SECONDS = 30
LISTENING_REVIEW_BUFFER_MINUTES = 5
DEFAULT_MINUTES = {"listening": 30, "reading": 60, "writing": 60, "speaking": 14}


def now_utc() -> datetime:
    return datetime.now(timezone.utc)


def start_attempt(
    user_id: str,
    test: dict[str, Any],
    mode: str,
    rec: Optional[str] = None,
    rank: Optional[int] = None,
) -> dict[str, Any]:
    if not db().table("learner_profiles").select("user_id").eq("user_id", user_id).execute().data:
        raise ForbiddenError("Chỉ tài khoản Learner được làm bài (Admin/Expert không làm bài)")
    if test.get("status") != "published":
        raise InvalidRequestError("Bài thi chưa được xuất bản")
    allowed = test.get("allowed_mode") or "both"
    if allowed not in ("both", mode):
        raise InvalidRequestError(f"Bài thi không cho phép chế độ {mode}")

    duration = test.get("duration_minutes") or DEFAULT_MINUTES.get(test["skill"], 60)
    # Listening Exam Mode streams Section 1->4 audio followed by a 2-minute final review period.
    # Add buffer on server deadline so forced auto-submit at 00:00 never hits 409 Conflict.
    effective_deadline_minutes = (
        duration + LISTENING_REVIEW_BUFFER_MINUTES
        if mode == "mock" and test.get("skill") == "listening"
        else duration
    )
    open_res = db().table("attempts").select("*").eq("learner_id", user_id).eq("test_id", test["id"]) \
        .eq("status", "in_progress").limit(1).execute()
    if open_res.data:
        attempt = open_res.data[0]
        # Nguồn chỉ hợp lệ khi impression tồn tại (cờ log bật), nên khi cờ tắt
        # không bao giờ ghi 3 cột rec_* (an toàn kể cả khi code chạy trước migration).
        if mode == "practice" and rec:
            attach_rec_to_open_attempt(user_id, attempt, rec, rank)
    elif mode == "mock":
        # Đề Mock do hệ thống chọn (mock_attempt_draw); theo test_id chỉ được làm tiếp bài đã bắt đầu.
        # Bài đã kết thúc (tự nộp khi hết giờ, nộp ở tab khác): trả bài đó để trang chuyển tới kết quả (spec 004 US2).
        closed = db().table("attempts").select("id, status, auto_submitted, submitted_at") \
            .eq("learner_id", user_id).eq("test_id", test["id"]).eq("mode", "mock") \
            .order("started_at", desc=True).limit(1).execute().data
        if closed:
            c = closed[0]
            return {"closed": True, "attempt_id": c["id"], "status": c["status"],
                    "auto_submitted": bool(c.get("auto_submitted")), "submitted_at": c.get("submitted_at"),
                    "test_id": test["id"], "skill": test["skill"], "mode": "mock"}
        raise ConflictError("Đề thi thử do hệ thống chọn ngẫu nhiên. Hãy bắt đầu từ mục Thi thử.")
    else:
        start = now_utc()
        insert_row: dict[str, Any] = {
            "learner_id": user_id, "test_id": test["id"], "skill": test["skill"], "mode": mode,
            "status": "in_progress", "started_at": start.isoformat(),
            "deadline_at": (start + timedelta(minutes=effective_deadline_minutes)).isoformat() if mode == "mock" else None,
        }
        if mode == "practice" and rec:
            rec_id, rec_rank = resolve_rec_attribution(user_id, test["id"], rec, rank)
            if rec_id is not None and rec_rank is not None:
                # Chỉ ghi khi nguồn hợp lệ (cờ log bật); giữ nguyên khi cờ tắt để tương thích trước migration.
                insert_row["rec_impression_id"] = rec_id
                insert_row["rec_rank"] = rec_rank
                insert_row["rec_attributed_at"] = start.isoformat()
        try:
            res = db().table("attempts").insert(insert_row).execute()
        except Exception as exc:
            if "mock_test_already_taken" in str(exc):
                raise ConflictError("Bạn đã hoàn thành đề thi thử (Mock Test) này rồi. Mỗi đề thi thử chỉ được làm 1 lần theo chuẩn BR-12.")
            raise
        if not res.data:
            raise InternalFailureError("Không thể tạo phiên làm bài thi")
        attempt = res.data[0]
    return {
        "attempt_id": attempt["id"], "test_id": attempt["test_id"], "skill": attempt["skill"],
        "mode": attempt["mode"], "started_at": attempt["started_at"],
        "deadline_at": attempt.get("deadline_at"), "duration_min": duration,
        "server_time": now_utc().isoformat(),   # để client quy hạn deadline_at về đồng hồ của mình
    }


def get_owned_attempt(attempt_id: str, user_id: Optional[str], is_admin: bool = False) -> Optional[dict[str, Any]]:
    res = db().table("attempts").select("*").eq("id", attempt_id).execute()
    if not res.data:
        return None
    attempt = res.data[0]
    if not is_admin and str(attempt["learner_id"]) != str(user_id):
        return None
    return attempt


def require_owned_attempt(attempt_id: str, user: Any, skill: str) -> dict[str, Any]:
    """Attempt của chính Learner đang đăng nhập, đúng kỹ năng; không phải chủ thì 404."""
    if not user:
        raise AuthenticationRequiredError("Vui lòng đăng nhập để nộp bài")
    attempt = get_owned_attempt(attempt_id, user.id)
    if not attempt or attempt["skill"] != skill:
        raise NotFoundError("Phiên làm bài không tồn tại")
    return attempt


def past_deadline(attempt: dict[str, Any]) -> bool:
    """Đã quá deadline + 30 s ân hạn (BR-07)."""
    deadline = attempt.get("deadline_at")
    return bool(deadline) and now_utc() > datetime.fromisoformat(deadline) + timedelta(seconds=LATE_GRACE_SECONDS)


def require_submitted(result: Optional[dict[str, Any]]) -> dict[str, Any]:
    """Function submit_* trả NULL khi attempt không còn in_progress (UC-08 E1: chỉ lần nộp đầu có hiệu lực)."""
    if result is None:
        raise ConflictError("Bài thi đã được nộp trước đó")
    return result
