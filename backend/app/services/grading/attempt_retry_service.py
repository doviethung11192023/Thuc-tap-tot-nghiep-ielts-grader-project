"""Tạo lại job chấm AI cho một attempt Writing/Speaking bị lỗi hoặc kẹt (học viên chủ bài hoặc Admin bấm).

Chỉ làm phần DB đồng bộ (kiểm bài có nội dung, gọi RPC tạo job, đặt attempt về grading);
đẩy job vào hàng đợi arq là việc async của route.

Learner chỉ được chấm lại bài lỗi (grading_failed) hoặc bài treo (grading quá STUCK_AFTER). Không cho
chấm lại bài đã có điểm: bản AI mới thay bản chính thức (publish_ai_evaluation), nên nếu cho thì
Learner "quay số" tới khi được band cao, mỗi lần tốn một lượt LLM. Admin không bị giới hạn này.
"""
from datetime import datetime, timedelta, timezone
from typing import Any, Optional

from app.core.domain_errors import ConflictError, InvalidRequestError
from app.db.supabase import db

STUCK_AFTER = timedelta(minutes=25)   # khớp lease grading_runs (source-of-truth UC-24)


def _latest_ai_evaluation(attempt_id: str) -> Optional[dict[str, Any]]:
    rows = db().table("evaluations").select("status, created_at") \
        .eq("attempt_id", attempt_id).eq("evaluator_type", "ai") \
        .order("created_at", desc=True).limit(1).execute().data or []
    return rows[0] if rows else None


def ensure_learner_can_retry(attempt: dict[str, Any], now: Optional[datetime] = None) -> None:
    """409 nếu bài không ở trạng thái lỗi hoặc treo."""
    status = attempt.get("status")
    if status == "grading_failed":
        return
    if status == "grading":
        latest = _latest_ai_evaluation(attempt["id"])
        if latest is None or latest.get("status") == "failed":
            return
        started = datetime.fromisoformat(str(latest["created_at"]).replace("Z", "+00:00"))
        if latest.get("status") != "done" and (now or datetime.now(timezone.utc)) - started >= STUCK_AFTER:
            return
        raise ConflictError("AI đang chấm bài này, vui lòng chờ")
    raise ConflictError("Chỉ chấm lại được bài chấm lỗi hoặc bị treo")


def create_retry_job(attempt_id: str, skill: str) -> dict:
    """Trả về kết quả RPC create_ai_grading_job (evaluation_id, runs). Bài trống thì từ chối."""
    task_nos = None
    if skill == "writing":
        essays = db().table("essays").select("id, word_count, content, writing_tasks(task_type)") \
            .eq("attempt_id", attempt_id).execute().data or []
        non_empty = [e for e in essays if (e.get("word_count") or 0) > 0 or (e.get("content") or "").strip()]
        if not non_empty:
            raise InvalidRequestError("Bài viết trống, không thể chấm lại")
        task_nos = sorted({1 if (e.get("writing_tasks") or {}).get("task_type") == "task1" else 2 for e in non_empty})
    else:
        confirmed = db().table("speaking_responses").select("id") \
            .eq("attempt_id", attempt_id).not_.is_("confirmed_at", "null").limit(1).execute().data or []
        if not confirmed:
            raise InvalidRequestError("Bài nói chưa có câu trả lời nào được lưu, không thể chấm lại")

    res = db().rpc("create_ai_grading_job", {
        "p_attempt_id": attempt_id,
        "p_skill": skill,
        "p_task_nos": task_nos,
    }).execute()

    job = res.data or {}
    db().table("attempts").update({"status": "grading"}).eq("id", attempt_id).execute()
    return job
