"""Tạo lại job chấm AI cho một attempt Writing/Speaking (học viên chủ bài hoặc Admin bấm).

Chỉ làm phần DB đồng bộ (kiểm bài có nội dung, gọi RPC tạo job, đặt attempt về grading);
đẩy job vào hàng đợi arq là việc async của route.

Luật cho Learner: mỗi bài tối đa MAX_AI_GRADINGS lần AI chấm xong, gồm lần chính thức và một lần
phúc khảo. Kết quả phúc khảo thay điểm chính thức (publish_ai_evaluation). Lần chấm lỗi không tính
lượt, nên bài lỗi (grading_failed) hoặc treo (grading quá STUCK_AFTER) vẫn chấm lại được khi còn lượt.
Không giới hạn thì Learner chấm lại tới khi được band cao, mỗi lần tốn một lượt LLM (rà soát bảo mật
2026-12-14). Bài đã có điểm Expert chính thức thì không phúc khảo AI. Admin không bị giới hạn này.
"""
from datetime import datetime, timedelta, timezone
from typing import Any, Optional

from app.core.domain_errors import ConflictError, InvalidRequestError
from app.db.supabase import db

MAX_AI_GRADINGS = 2                    # 1 lần chính thức + 1 lần phúc khảo
STUCK_AFTER = timedelta(minutes=25)   # khớp lease grading_runs (source-of-truth UC-24)


def _evaluations(attempt_id: str) -> list[dict[str, Any]]:
    """Mọi evaluation của bài, mới nhất trước."""
    return db().table("evaluations").select("evaluator_type, status, is_official, created_at") \
        .eq("attempt_id", attempt_id).order("created_at", desc=True).execute().data or []


def _is_stuck(evaluation: dict[str, Any], now: datetime) -> bool:
    started = datetime.fromisoformat(str(evaluation["created_at"]).replace("Z", "+00:00"))
    return evaluation.get("status") not in ("done", "failed") and now - started >= STUCK_AFTER


def learner_regrade_status(attempt: dict[str, Any], now: Optional[datetime] = None) -> dict[str, Any]:
    """{allowed, left, reason}: Learner có được bấm chấm lại / phúc khảo AI bài này không."""
    evaluations = _evaluations(attempt["id"])
    ai = [e for e in evaluations if e.get("evaluator_type") == "ai"]
    left = max(0, MAX_AI_GRADINGS - sum(1 for e in ai if e.get("status") == "done"))

    def verdict(allowed: bool, reason: str = "") -> dict[str, Any]:
        return {"allowed": allowed, "left": left, "reason": reason}

    if any(e.get("evaluator_type") == "expert" and e.get("is_official") for e in evaluations):
        return verdict(False, "Bài đã có điểm Chuyên gia chính thức")
    if left == 0:
        return verdict(False, "Bài đã dùng hết lượt phúc khảo AI")
    status = attempt.get("status")
    if status in ("scored", "grading_failed"):
        return verdict(True)
    if status == "grading":
        latest = ai[0] if ai else None
        if latest is None or latest.get("status") == "failed" or _is_stuck(latest, now or datetime.now(timezone.utc)):
            return verdict(True)
        return verdict(False, "AI đang chấm bài này, vui lòng chờ")
    return verdict(False, "Bài chưa ở trạng thái chấm lại được")


def ensure_learner_can_retry(attempt: dict[str, Any], now: Optional[datetime] = None) -> None:
    """409 kèm lý do nếu Learner không được chấm lại."""
    status = learner_regrade_status(attempt, now)
    if not status["allowed"]:
        raise ConflictError(status["reason"])


def _claim_for_retry(attempt_id: str, expected_status: str) -> None:
    """Chuyển attempt sang grading chỉ khi trạng thái chưa đổi, để hai lần bấm cùng lúc không tạo hai
    lượt chấm (cả hai cùng qua bước kiểm 'còn lượt')."""
    if expected_status == "grading":
        return
    claimed = db().table("attempts").update({"status": "grading"}) \
        .eq("id", attempt_id).eq("status", expected_status).execute().data
    if not claimed:
        raise ConflictError("Bài đang được chấm lại, vui lòng chờ")


def create_retry_job(attempt_id: str, skill: str, expected_status: Optional[str] = None) -> dict:
    """Trả về kết quả RPC create_ai_grading_job (evaluation_id, runs). Bài trống thì từ chối.
    expected_status (luồng Learner): giữ chỗ attempt từ trạng thái này sang grading trước khi tạo job."""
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

    if expected_status is not None:
        _claim_for_retry(attempt_id, expected_status)
    res = db().rpc("create_ai_grading_job", {
        "p_attempt_id": attempt_id,
        "p_skill": skill,
        "p_task_nos": task_nos,
    }).execute()

    job = res.data or {}
    db().table("attempts").update({"status": "grading"}).eq("id", attempt_id).execute()
    return job
