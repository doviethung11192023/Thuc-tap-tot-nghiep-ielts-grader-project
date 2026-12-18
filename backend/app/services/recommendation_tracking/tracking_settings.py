"""Đọc và cache cờ bật/tắt ghi log gợi ý từ bảng system_settings (fail-open)."""
import logging
import threading
from datetime import datetime, timezone
from typing import Any

from app.db.supabase import db

logger = logging.getLogger(__name__)

SETTING_KEY = "recommendation_tracking"
CACHE_TTL_SECONDS = 120
ERROR_CACHE_TTL_SECONDS = 30
DEFAULT_SETTINGS: dict[str, Any] = {"logging_enabled": False}

_cache: dict[str, tuple[dict[str, Any], float]] = {}
_cache_lock = threading.Lock()


def clear_tracking_settings_cache() -> None:
    """Xoá cache cờ tracking (dùng trong test hoặc khi cần làm mới ngay)."""
    with _cache_lock:
        _cache.pop(SETTING_KEY, None)


def get_tracking_settings() -> dict[str, Any]:
    """Lấy cấu hình recommendation_tracking (cache 120s; lỗi DB trả về tắt để fail-open)."""
    now = datetime.now(timezone.utc).timestamp()
    with _cache_lock:
        cached = _cache.get(SETTING_KEY)
        if cached and now < cached[1]:
            return dict(cached[0])

    try:
        rows = (
            db()
            .table("system_settings")
            .select("value")
            .eq("key", SETTING_KEY)
            .limit(1)
            .execute()
            .data
            or []
        )
        raw_val = rows[0].get("value") if rows and isinstance(rows[0].get("value"), dict) else {}
        cfg = {"logging_enabled": bool(raw_val.get("logging_enabled", False))}
    except Exception as exc:
        logger.warning("Không đọc được system_settings.%s (mặc định tắt logging): %s", SETTING_KEY, exc)
        with _cache_lock:
            _cache[SETTING_KEY] = (dict(DEFAULT_SETTINGS), datetime.now(timezone.utc).timestamp() + ERROR_CACHE_TTL_SECONDS)
        return dict(DEFAULT_SETTINGS)

    with _cache_lock:
        _cache[SETTING_KEY] = (cfg, datetime.now(timezone.utc).timestamp() + CACHE_TTL_SECONDS)
    return dict(cfg)


def is_logging_enabled() -> bool:
    """Kiểm tra cờ ghi nhận impression Tầng 3 đang bật hay tắt."""
    return bool(get_tracking_settings().get("logging_enabled", False))
