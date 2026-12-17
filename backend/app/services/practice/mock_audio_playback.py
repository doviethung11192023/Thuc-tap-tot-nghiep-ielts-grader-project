"""
Audio Listening Mock phát đúng một lần (BR-07, FR-10).

Server ghi giờ bắt đầu phát từng section (attempt_sections.audio_played_at), chỉ lần đầu có hiệu lực.
Tải lại trang, đóng tab hay đổi máy: audio chạy tiếp theo giờ thật tính từ mốc đó, không nghe lại từ đầu.
"""
from datetime import datetime
from typing import Any

from app.core.domain_errors import ConflictError, InvalidRequestError, NotFoundError
from app.db.supabase import db
from app.services.practice.practice_attempt_lifecycle import now_utc, past_deadline


def _elapsed_seconds(played_at: str) -> float:
    return max(0.0, round((now_utc() - datetime.fromisoformat(played_at)).total_seconds(), 1))


def played_sections(attempt: dict[str, Any]) -> dict[str, float]:
    """{section_id: số giây đã trôi qua từ lúc bắt đầu phát}; chỉ có ở Listening Mock."""
    if attempt.get("skill") != "listening" or attempt.get("mode") != "mock":
        return {}
    rows = db().table("attempt_sections").select("section_id, audio_played_at") \
        .eq("attempt_id", attempt["id"]).execute().data or []
    return {r["section_id"]: _elapsed_seconds(r["audio_played_at"]) for r in rows if r.get("audio_played_at")}


def record_audio_play(attempt: dict[str, Any], section_id: str) -> dict[str, Any]:
    """Ghi lượt phát đầu tiên của section; gọi lại chỉ trả thời gian đã trôi qua, không đặt lại mốc."""
    if attempt["skill"] != "listening" or attempt["mode"] != "mock":
        raise InvalidRequestError("Chỉ ghi lượt phát audio cho bài Listening thi thử")
    if attempt["status"] != "in_progress":
        raise ConflictError("Bài thi đã được nộp")
    if past_deadline(attempt):
        raise ConflictError("Đã quá thời gian làm bài")
    if not db().table("sections").select("id").eq("id", section_id).eq("test_id", attempt["test_id"]).execute().data:
        raise NotFoundError("Phần thi không thuộc đề này")

    db().table("attempt_sections").upsert(
        {"attempt_id": attempt["id"], "section_id": section_id, "test_id": attempt["test_id"],
         "started_at": attempt["started_at"]},
        on_conflict="attempt_id,section_id", ignore_duplicates=True).execute()
    # Điều kiện IS NULL: hai tab cùng phát thì chỉ lượt đầu ghi được mốc
    db().table("attempt_sections").update({"audio_played_at": now_utc().isoformat()}) \
        .eq("attempt_id", attempt["id"]).eq("section_id", section_id).is_("audio_played_at", "null").execute()
    return {"section_id": section_id, "elapsed_sec": played_sections(attempt).get(section_id, 0.0)}
