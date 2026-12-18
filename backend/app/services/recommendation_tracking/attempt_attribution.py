"""Kiểm chứng hợp lệ tham số rec & rank và gắn nguồn gợi ý cho attempt (fail-open)."""
from datetime import datetime, timezone
import json
import logging
from typing import Any, Optional
from uuid import UUID

from app.db.supabase import db

logger = logging.getLogger(__name__)


def _extract_test_ids(raw_items: Any) -> set[str]:
    items = raw_items
    if isinstance(items, str):
        try:
            items = json.loads(items)
        except Exception:
            return set()
    if not isinstance(items, list):
        return set()
    return {
        str(it["test_id"])
        for it in items
        if isinstance(it, dict) and it.get("test_id")
    }


def resolve_rec_attribution(
    user_id: str,
    test_id: str,
    rec: Optional[str],
    rank: Optional[int],
) -> tuple[Optional[str], Optional[int]]:
    """Trả (rec_uuid, rank) nếu impression thuộc user và chứa test_id; sai/lỗi thì (None, None)."""
    if not rec or rank is None or isinstance(rank, bool) or not (1 <= rank <= 10):
        return (None, None)

    try:
        rec_uuid = str(UUID(str(rec)))
    except Exception:
        logger.debug("Bỏ qua rec attribution: rec không phải UUID (%r)", rec)
        return (None, None)

    try:
        rows = (
            db()
            .table("recommendation_impressions")
            .select("id, learner_id, items")
            .eq("id", rec_uuid)
            .limit(1)
            .execute()
            .data
            or []
        )
    except Exception as exc:
        logger.warning("Lỗi đọc recommendation_impressions khi gắn nguồn attempt (fail-open): %s", exc)
        return (None, None)

    if not rows:
        logger.debug("Không tìm thấy impression id=%s để gắn nguồn", rec_uuid)
        return (None, None)

    row = rows[0]
    if str(row.get("learner_id")) != str(user_id):
        logger.debug("Bỏ qua rec attribution: impression id=%s không thuộc user=%s", rec_uuid, user_id)
        return (None, None)

    if str(test_id) not in _extract_test_ids(row.get("items")):
        logger.debug("Bỏ qua rec attribution: test_id=%s không nằm trong impression id=%s", test_id, rec_uuid)
        return (None, None)

    return (rec_uuid, int(rank))


def attach_rec_to_open_attempt(
    user_id: str,
    attempt: dict[str, Any],
    rec: Optional[str],
    rank: Optional[int],
) -> bool:
    """Gắn nguồn gợi ý cho bài practice dở nếu chưa có nguồn; giữ nguồn đầu tiên, fail-open."""
    if attempt.get("mode") != "practice" or attempt.get("rec_impression_id") is not None:
        return False

    rec_id, rec_rank = resolve_rec_attribution(user_id, str(attempt["test_id"]), rec, rank)
    if rec_id is None or rec_rank is None:
        return False

    attributed_at = datetime.now(timezone.utc).isoformat()
    try:
        # Chốt điều kiện rec_impression_id IS NULL ở DB để hai tab mở bài cùng lúc không ghi đè nguồn đầu tiên.
        res = (
            db()
            .table("attempts")
            .update({
                "rec_impression_id": rec_id,
                "rec_rank": rec_rank,
                "rec_attributed_at": attributed_at,
            })
            .eq("id", attempt["id"])
            .eq("learner_id", user_id)
            .is_("rec_impression_id", "null")
            .execute()
        )
        return bool(res.data)
    except Exception as exc:
        # Fail-open: không bao giờ làm hỏng luồng mở lại bài dở khi ghi attribution lỗi.
        logger.warning("Lỗi gắn nguồn gợi ý cho bài practice đang mở (fail-open): %s", exc)
        return False
