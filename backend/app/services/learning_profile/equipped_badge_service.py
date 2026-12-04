"""Dịch vụ chọn & ghim Huy hiệu Thành tích cạnh tên học viên (Phương án 1 - Smart Auto-Equip)."""
from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

from app.core.domain_errors import ForbiddenError, InvalidRequestError

BADGE_CATALOG_META: Dict[str, Dict[str, str]] = {
    "streak_bronze": {"id": "streak_bronze", "pillar": "streak", "tier": "bronze", "title": "Khởi động Bền bỉ"},
    "streak_silver": {"id": "streak_silver", "pillar": "streak", "tier": "silver", "title": "Chiến binh Kỷ luật"},
    "streak_gold": {"id": "streak_gold", "pillar": "streak", "tier": "gold", "title": "Bậc thầy Thói quen"},
    "mastery_bronze": {"id": "mastery_bronze", "pillar": "mastery", "tier": "bronze", "title": "Toàn diện 4 Kỹ năng"},
    "mastery_silver": {"id": "mastery_silver", "pillar": "mastery", "tier": "silver", "title": "Chinh phục Full Mock"},
    "mastery_gold": {"id": "mastery_gold", "pillar": "mastery", "tier": "gold", "title": "Thạo dạng Chuyên sâu"},
    "breakthrough_bronze": {
        "id": "breakthrough_bronze",
        "pillar": "breakthrough",
        "tier": "bronze",
        "title": "Bước nhảy Đầu tiên",
    },
    "breakthrough_silver": {
        "id": "breakthrough_silver",
        "pillar": "breakthrough",
        "tier": "silver",
        "title": "Chạm ngưỡng Bứt phá",
    },
    "breakthrough_gold": {
        "id": "breakthrough_gold",
        "pillar": "breakthrough",
        "tier": "gold",
        "title": "Cán đích Mục tiêu",
    },
}

VALID_BADGE_IDS = frozenset(BADGE_CATALOG_META.keys())
_TIER_RANK = {"gold": 3, "silver": 2, "bronze": 1}
_PILLAR_RANK = {"breakthrough": 3, "mastery": 2, "streak": 1}


def badge_sort_key(badge_id: str) -> Tuple[int, int]:
    """Xếp hạng huy hiệu theo tầng (Vàng > Bạc > Đồng) và trụ cột (Bứt phá > Thành thạo > Kiên trì)."""
    meta = BADGE_CATALOG_META.get(badge_id)
    if not meta:
        return (0, 0)
    return (_TIER_RANK.get(meta["tier"], 0), _PILLAR_RANK.get(meta["pillar"], 0))


def resolve_equipped_badge(
    badges_payload: Optional[Dict[str, Any]],
    stored_badge_id: Optional[str],
    fallback_unlocked_codes: Optional[List[str]] = None,
) -> Optional[Dict[str, str]]:
    """
    Trả về huy hiệu hiển thị cạnh tên (Option 1):
    - stored_badge_id == 'none': học viên chủ động ẩn -> None.
    - stored_badge_id hợp lệ & vẫn đang unlocked: trả huy hiệu đó.
    - NULL hoặc huy hiệu cũ không còn unlocked: Smart Auto-Equip huy hiệu cao nhất đã mở khóa.
    """
    if stored_badge_id == "none":
        return None

    if badges_payload is not None:
        unlocked_ids = [
            str(b["id"])
            for b in (badges_payload.get("badges") or [])
            if b.get("unlocked") and b.get("id") in VALID_BADGE_IDS
        ]
        if stored_badge_id in unlocked_ids:
            return dict(BADGE_CATALOG_META[stored_badge_id])
        if unlocked_ids:
            best_id = max(unlocked_ids, key=badge_sort_key)
            return dict(BADGE_CATALOG_META[best_id])
        return None

    if stored_badge_id in VALID_BADGE_IDS:
        return dict(BADGE_CATALOG_META[stored_badge_id])

    valid_codes = [c for c in (fallback_unlocked_codes or []) if c in VALID_BADGE_IDS]
    if valid_codes:
        best_id = max(valid_codes, key=badge_sort_key)
        return dict(BADGE_CATALOG_META[best_id])
    return None


def equip_learner_badge(user_id: str, badge_id: Optional[str]) -> Dict[str, Any]:
    """Xác thực quyền sở hữu & lưu lựa chọn ghim/ẩn huy hiệu cạnh tên (chống spoofing)."""
    from .common import clear_admin_analytics_cache
    from .gamification_state_store import update_equipped_badge_id
    from .overview_aggregator import compute_learning_profile_overview

    if badge_id is None or badge_id == "none":
        update_equipped_badge_id(user_id, "none")
        clear_admin_analytics_cache()
        return {"equipped_badge_id": "none", "equipped_badge": None}

    if badge_id not in VALID_BADGE_IDS:
        raise InvalidRequestError("Mã huy hiệu không hợp lệ")

    overview = compute_learning_profile_overview(user_id)
    badge_list = (overview.get("badges") or {}).get("badges") or []
    is_unlocked = any(b.get("id") == badge_id and bool(b.get("unlocked")) for b in badge_list)
    if not is_unlocked:
        raise ForbiddenError("Bạn chưa mở khóa huy hiệu này nên không thể ghim cạnh tên")

    update_equipped_badge_id(user_id, badge_id)
    clear_admin_analytics_cache()
    return {"equipped_badge_id": badge_id, "equipped_badge": dict(BADGE_CATALOG_META[badge_id])}
