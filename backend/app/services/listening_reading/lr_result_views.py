"""
Kết quả Listening/Reading:
- GET /test-practice/attempts/{id}/summary : band, số câu đúng, thống kê theo dạng câu
- GET /test-practice/attempts/{id}/detail  : đáp án, lời giải, dẫn chứng, transcript (FR-14, chỉ sau khi nộp)
"""
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from typing import Any, Optional

from app.core.domain_errors import InvalidRequestError, NotFoundError

from app.services.listening_reading.lr_test_content import build_lr_sections, load_lr_test
from app.db.supabase import db


# Dùng chung cho mọi request: db() giữ một client Supabase cho mỗi luồng, nên tạo pool mới mỗi lần
# là dựng lại client và bắt tay TLS cho từng truy vấn (đo được ~160 ms mỗi request)
_READ_POOL = ThreadPoolExecutor(max_workers=12, thread_name_prefix="lr-result")


def _compute_time_spent_sec(attempt: dict[str, Any]) -> Optional[int]:
    started, submitted = attempt.get("started_at"), attempt.get("submitted_at")
    if not started or not submitted:
        return None
    try:
        start_dt = datetime.fromisoformat(str(started).replace("Z", "+00:00"))
        sub_dt = datetime.fromisoformat(str(submitted).replace("Z", "+00:00"))
        return max(0, int((sub_dt - start_dt).total_seconds()))
    except (ValueError, TypeError):
        return None

def _title(test_id: str) -> str:
    rows = db().table("tests").select("title").eq("id", test_id).execute().data
    return (rows[0]["title"] if rows else None) or "IELTS Practice Test"


def _band(attempt: dict[str, Any]):
    return float(attempt["lr_band"]) if attempt.get("lr_band") is not None else None


def build_lr_summary(attempt: dict[str, Any]) -> dict[str, Any]:
    f_answers = _READ_POOL.submit(
        lambda: db().table("answers").select("is_correct, questions(question_groups(question_type, subtype))")
        .eq("attempt_id", attempt["id"]).execute().data or []
    )
    f_title = _READ_POOL.submit(_title, attempt["test_id"])
    rows = f_answers.result()
    title = f_title.result()
    stats: dict[str, dict[str, int]] = defaultdict(lambda: {"total": 0, "correct": 0})
    for a in rows:
        group = ((a.get("questions") or {}).get("question_groups") or {})
        code = group.get("question_type") or "other"
        stats[code]["total"] += 1
        stats[code]["correct"] += int(bool(a.get("is_correct")))
    formats = [{
        "code": code, "name": code.replace("_", " ").capitalize(),
        "total_questions": v["total"], "correct_answers": v["correct"],
        "correct_rate": round(v["correct"] / max(1, v["total"]) * 100, 1),
        "incorrect_rate": round(100 - v["correct"] / max(1, v["total"]) * 100, 1),
    } for code, v in stats.items()]
    return {
        "attempt_id": attempt["id"], "test_id": attempt["test_id"], "title": title,
        "skill": attempt["skill"], "mode": attempt["mode"],
        "status": attempt["status"],
        "overall_band": _band(attempt),
        "correct_count": attempt.get("raw_score") or 0,
        "total_questions": attempt.get("question_count") or len(rows),
        "time_spent_sec": _compute_time_spent_sec(attempt),
        "submitted_at": attempt.get("submitted_at") or attempt.get("started_at"),
        "task_formats_result": formats,
    }


def build_lr_detail(attempt: dict[str, Any]) -> dict[str, Any]:
    if attempt["status"] in ("in_progress", "abandoned"):
        raise InvalidRequestError("Chỉ xem đáp án sau khi nộp bài")   # FR-14
    f_test = _READ_POOL.submit(load_lr_test, attempt["test_id"])
    f_answers = _READ_POOL.submit(
        lambda: db().table("answers").select("question_id, answer, is_correct")
        .eq("attempt_id", attempt["id"]).execute().data or []
    )
    f_sections = _READ_POOL.submit(
        lambda: {
            r["section_id"]
            for r in (
                db().table("attempt_sections").select("section_id")
                .eq("attempt_id", attempt["id"]).execute().data or []
            )
        }
    )
    test = f_test.result()
    if not test:
        raise NotFoundError("Bài thi không tồn tại")
    answer_rows = f_answers.result()
    practiced = f_sections.result()
    sections = build_lr_sections(test, with_keys=True, answers={a["question_id"]: a for a in answer_rows},
                                 only_sections=practiced or None)
    return {
        "attempt_id": attempt["id"], "test_id": attempt["test_id"], "title": test["title"],
        "skill": attempt["skill"], "overall_band": _band(attempt),
        "correct_count": attempt.get("raw_score") or 0, "submitted_at": attempt.get("submitted_at"),
        "sections": sections,
    }
