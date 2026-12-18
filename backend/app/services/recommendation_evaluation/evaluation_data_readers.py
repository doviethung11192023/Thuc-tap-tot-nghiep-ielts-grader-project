"""Các hàm chỉ đọc dữ liệu đánh giá gợi ý qua supabase-py trong cửa sổ ngày giới hạn."""
from datetime import datetime, timezone
import logging
from typing import Any, Optional

from app.db.supabase import db

from .settings_validators import EXCLUDED_LEARNERS_KEY

logger = logging.getLogger(__name__)
ROW_LIMIT = 20000
VALID_DAYS = (7, 30, 90)
_CHUNK_SIZE = 200


def parse_iso_dt(raw: Any) -> Optional[datetime]:
    """Parse chuỗi ISO Postgres sang datetime UTC (trả None nếu thiếu/lỗi)."""
    if not raw:
        return None
    try:
        dt = datetime.fromisoformat(str(raw).replace("Z", "+00:00"))
        return (dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt).astimezone(timezone.utc)
    except ValueError:
        return None


def get_excluded_learner_ids() -> set[str]:
    """Đọc danh sách UUID tài khoản nội bộ cần loại khỏi thống kê từ system_settings."""
    try:
        rows = (
            db()
            .table("system_settings")
            .select("value")
            .eq("key", EXCLUDED_LEARNERS_KEY)
            .limit(1)
            .execute()
            .data
            or []
        )
        raw = rows[0].get("value") if rows else []
        if isinstance(raw, list):
            return {str(v).lower() for v in raw if v}
    except Exception as exc:
        logger.warning("Không đọc được %s (dùng rỗng): %s", EXCLUDED_LEARNERS_KEY, exc)
    return set()


def read_impressions(since_iso: str, excluded: set[str]) -> tuple[list[dict[str, Any]], bool]:
    """Đọc recommendation_impressions trong cửa sổ ngày; đánh dấu truncated nếu chạm ROW_LIMIT."""
    rows = (
        db()
        .table("recommendation_impressions")
        .select("id, learner_id, engine, experiment_key, arm, priority_skill, weak_spot, items, list_hash, created_at")
        .gte("created_at", since_iso)
        .limit(ROW_LIMIT)
        .execute()
        .data
        or []
    )
    truncated = len(rows) >= ROW_LIMIT
    filtered = [r for r in rows if str(r.get("learner_id") or "").lower() not in excluded]
    return filtered, truncated


def read_attributed_attempts(imp_ids: set[str], excluded: set[str]) -> tuple[list[dict[str, Any]], bool]:
    """Đọc attempts đã gắn rec_impression_id (không đọc rec_attributed_at vì migration chưa áp)."""
    if not imp_ids:
        return [], False
    rows = (
        db()
        .table("attempts")
        .select("id, learner_id, test_id, skill, status, rec_impression_id, rec_rank, started_at, submitted_at")
        .not_.is_("rec_impression_id", "null")
        .limit(ROW_LIMIT)
        .execute()
        .data
        or []
    )
    truncated = len(rows) >= ROW_LIMIT
    out = [
        r for r in rows
        if str(r.get("rec_impression_id") or "") in imp_ids
        and str(r.get("learner_id") or "").lower() not in excluded
    ]
    return out, truncated


def read_learner_window_attempts(
    learner_ids: list[str],
    since_dt: datetime,
    until_dt: datetime,
) -> tuple[list[dict[str, Any]], bool]:
    """Đọc attempts của nhóm learner có impression để tính follow_7d và retention_7d."""
    if not learner_ids:
        return [], False
    out: list[dict[str, Any]] = []
    truncated = False
    for idx in range(0, len(learner_ids), _CHUNK_SIZE):
        chunk = learner_ids[idx:idx + _CHUNK_SIZE]
        rows = (
            db()
            .table("attempts")
            .select("learner_id, test_id, status, started_at, submitted_at")
            .in_("learner_id", chunk)
            .limit(ROW_LIMIT)
            .execute()
            .data
            or []
        )
        if len(rows) >= ROW_LIMIT:
            truncated = True
        for r in rows:
            st = parse_iso_dt(r.get("started_at"))
            sub = parse_iso_dt(r.get("submitted_at"))
            if (st is not None and since_dt <= st <= until_dt) or (sub is not None and since_dt <= sub <= until_dt):
                out.append(r)
    return out, truncated


def read_consents(excluded: set[str]) -> tuple[list[dict[str, Any]], bool]:
    rows = (
        db()
        .table("research_consents")
        .select("learner_id, consent_version, consented_at, withdrawn_at")
        .limit(ROW_LIMIT)
        .execute()
        .data
        or []
    )
    return [r for r in rows if str(r.get("learner_id") or "").lower() not in excluded], len(rows) >= ROW_LIMIT


def read_assignments(excluded: set[str]) -> tuple[list[dict[str, Any]], bool]:
    rows = (
        db()
        .table("experiment_assignments")
        .select("learner_id, experiment_key, arm, consent_at, assigned_at, withdrawn_at")
        .limit(ROW_LIMIT)
        .execute()
        .data
        or []
    )
    return [r for r in rows if str(r.get("learner_id") or "").lower() not in excluded], len(rows) >= ROW_LIMIT


def read_goal_history(since_iso: str, excluded: set[str]) -> tuple[list[dict[str, Any]], bool]:
    rows = (
        db()
        .table("learner_goal_history")
        .select("learner_id, target_overall, changed_at")
        .gte("changed_at", since_iso)
        .limit(ROW_LIMIT)
        .execute()
        .data
        or []
    )
    return [r for r in rows if str(r.get("learner_id") or "").lower() not in excluded], len(rows) >= ROW_LIMIT


def read_current_targets(excluded: set[str]) -> tuple[list[dict[str, Any]], bool]:
    rows = (
        db()
        .table("learner_profiles")
        .select("user_id, target_overall")
        .limit(ROW_LIMIT)
        .execute()
        .data
        or []
    )
    return [r for r in rows if str(r.get("user_id") or "").lower() not in excluded], len(rows) >= ROW_LIMIT
