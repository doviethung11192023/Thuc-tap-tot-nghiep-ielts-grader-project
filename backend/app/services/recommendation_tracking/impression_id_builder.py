"""Chuẩn hoá danh sách gợi ý, tính list_hash và sinh impression_id tất định theo ngày VN."""
import hashlib
import json
import uuid
from datetime import datetime, timezone
from typing import Any, Optional
from zoneinfo import ZoneInfo

VN_TZ = ZoneInfo("Asia/Ho_Chi_Minh")
# Namespace UUIDv5 cố định cho impression Tầng 3 — giữ bất biến để id tất định xuyên suốt mọi worker.
IMPRESSION_UUID_NAMESPACE = uuid.UUID("7f3b8c2a-9c41-4e5d-a8e2-1d6c5b4a9012")


def vn_today_iso(now: Optional[datetime] = None) -> str:
    """Trả về ngày hiện tại theo múi giờ Asia/Ho_Chi_Minh (YYYY-MM-DD)."""
    dt = now or datetime.now(timezone.utc)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(VN_TZ).date().isoformat()


def normalize_items(engine: str, payload: dict[str, Any]) -> list[dict[str, Any]]:
    """Trích xuất danh sách items chuẩn hoá từ output của Engine A (next_step) hoặc B (roadmap)."""
    if engine == "next_step":
        raw_items = payload.get("suggestions") or []
        return [
            {
                "rank": rank,
                "test_id": str(it["test_id"]) if it.get("test_id") else None,
                "parts": list(it.get("parts") or []),
                "kind": it.get("kind"),
                "predicted_correct": it.get("predicted_correct"),
                "match_score": None,
            }
            for rank, it in enumerate(raw_items, start=1)
        ]

    raw_items = (payload.get("roadmap") or {}).get("recommended_tests") or []
    return [
        {
            "rank": rank,
            "test_id": (
                str(it["id"])
                if it.get("id") and it.get("action_type") != "random_mock"
                else None
            ),
            "parts": list(it.get("parts") or []),
            "kind": it.get("action_type") or it.get("recommended_mode") or "link",
            "predicted_correct": None,
            "match_score": it.get("match_score"),
        }
        for rank, it in enumerate(raw_items, start=1)
    ]


def list_hash(engine: str, items: list[dict[str, Any]]) -> str:
    """SHA-256 của danh sách (rank, test_id, parts, kind) dạng JSON chuẩn hoá, không phụ thuộc thứ tự key."""
    canonical = [
        [
            int(it.get("rank") or idx + 1),
            it.get("test_id"),
            list(it.get("parts") or []),
            it.get("kind"),
        ]
        for idx, it in enumerate(items)
    ]
    encoded = json.dumps(
        {"engine": engine, "items": canonical},
        sort_keys=True,
        ensure_ascii=False,
        separators=(",", ":"),
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def impression_id(learner_id: str, engine: str, items_hash: str, vn_date: Optional[str] = None) -> str:
    """Sinh UUIDv5 tất định cho một lần hiển thị gợi ý duy nhất trong ngày VN."""
    day_key = vn_date or vn_today_iso()
    raw = f"{learner_id}|{engine}|{items_hash}|{day_key}"
    return str(uuid.uuid5(IMPRESSION_UUID_NAMESPACE, raw))
