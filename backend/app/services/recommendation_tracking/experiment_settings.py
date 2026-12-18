"""Đọc và cache cấu hình thực nghiệm đánh giá hệ gợi ý từ system_settings (fail-safe)."""
import logging
import threading
from datetime import datetime, timezone
from typing import Any, Optional

from app.db.supabase import db

from .tracking_settings import is_logging_enabled

logger = logging.getLogger(__name__)

SETTING_KEY = "experiment_config"
CACHE_TTL_SECONDS = 120
ERROR_CACHE_TTL_SECONDS = 30
VALID_ACTIVES = ("none", "aa", "mrt", "rct")

DEFAULT_EXPERIMENT_CONFIG: dict[str, Any] = {
    "active": "none",
    "aa_key": "aa_v1",
    "mrt_key": "mrt_next_step_v1",
    "rct_key": "rct_roadmap_v1",
    "p_treatment": 0.5,
    "starts_at": None,
    "ends_at": None,
    "consent_version": "v1",
}

_cache: dict[str, tuple[dict[str, Any], float]] = {}
_cache_lock = threading.Lock()


def clear_experiment_settings_cache() -> None:
    """Xoá cache cấu hình thực nghiệm."""
    with _cache_lock:
        _cache.pop(SETTING_KEY, None)


def _normalize_config(raw: Any) -> dict[str, Any]:
    data = raw if isinstance(raw, dict) else {}
    active = str(data.get("active") or "none").lower()
    if active not in VALID_ACTIVES:
        active = "none"
    try:
        p_val = float(data.get("p_treatment", 0.5))
    except (TypeError, ValueError):
        p_val = 0.5
    if not (0.0 <= p_val <= 1.0):
        p_val = 0.5
    return {
        "active": active,
        "aa_key": str(data.get("aa_key") or DEFAULT_EXPERIMENT_CONFIG["aa_key"]),
        "mrt_key": str(data.get("mrt_key") or DEFAULT_EXPERIMENT_CONFIG["mrt_key"]),
        "rct_key": str(data.get("rct_key") or DEFAULT_EXPERIMENT_CONFIG["rct_key"]),
        "p_treatment": p_val,
        "starts_at": data.get("starts_at") or None,
        "ends_at": data.get("ends_at") or None,
        "consent_version": str(data.get("consent_version") or DEFAULT_EXPERIMENT_CONFIG["consent_version"]),
    }


def _parse_iso_utc(raw: Any) -> Optional[datetime]:
    if not raw:
        return None
    dt = datetime.fromisoformat(str(raw).replace("Z", "+00:00"))
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def get_experiment_config() -> dict[str, Any]:
    """Lấy experiment_config (cache 120s; lỗi DB cache tắt 'none' trong 30s để fail-safe)."""
    now_ts = datetime.now(timezone.utc).timestamp()
    with _cache_lock:
        cached = _cache.get(SETTING_KEY)
        if cached and now_ts < cached[1]:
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
        cfg = _normalize_config(rows[0].get("value") if rows else None)
    except Exception as exc:
        logger.warning("Không đọc được system_settings.%s (tạm tắt thực nghiệm 30s): %s", SETTING_KEY, exc)
        with _cache_lock:
            _cache[SETTING_KEY] = (dict(DEFAULT_EXPERIMENT_CONFIG), datetime.now(timezone.utc).timestamp() + ERROR_CACHE_TTL_SECONDS)
        return dict(DEFAULT_EXPERIMENT_CONFIG)

    with _cache_lock:
        _cache[SETTING_KEY] = (cfg, datetime.now(timezone.utc).timestamp() + CACHE_TTL_SECONDS)
    return dict(cfg)


def get_effective_experiment(now: Optional[datetime] = None) -> dict[str, Any]:
    """Trả cấu hình thực nghiệm kèm effective_active sau khi kiểm tra cờ logging và khung giờ."""
    cfg = get_experiment_config()
    now_utc = (now or datetime.now(timezone.utc))
    if now_utc.tzinfo is None:
        now_utc = now_utc.replace(tzinfo=timezone.utc)
    now_utc = now_utc.astimezone(timezone.utc)

    active = cfg["active"]
    if not is_logging_enabled() or active == "none":
        return {**cfg, "effective_active": "none", "experiment_key": None}

    try:
        start_dt = _parse_iso_utc(cfg["starts_at"])
        end_dt = _parse_iso_utc(cfg["ends_at"])
    except ValueError:
        logger.warning("Cấu hình starts_at/ends_at của experiment_config không hợp lệ; tạm coi là 'none'")
        return {**cfg, "effective_active": "none", "experiment_key": None}

    if (start_dt and now_utc < start_dt) or (end_dt and now_utc > end_dt):
        return {**cfg, "effective_active": "none", "experiment_key": None}

    key_map = {"aa": cfg["aa_key"], "mrt": cfg["mrt_key"], "rct": cfg["rct_key"]}
    return {**cfg, "effective_active": active, "experiment_key": key_map[active]}
