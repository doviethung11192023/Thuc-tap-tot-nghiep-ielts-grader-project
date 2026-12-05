"""Dynamic Site Guide configuration store in system_settings (zero new DB tables)."""
import json
from datetime import datetime, timezone
from typing import Any, Dict, List

from app.db.supabase import db
from app.services.guide.mascot_library_store import BUILTIN_MASCOTS, list_all_mascots, resolve_mascot_url
from app.services.learning_profile.common import get_from_cache, set_to_cache

SITE_GUIDE_SETTING_KEY = "site_guide_config"
SITE_GUIDE_CACHE_KEY = "site_guide_config_v1"
SITE_GUIDE_REDIS_KEY = "site_guide:config:v1"

DEFAULT_SITE_GUIDE_CONFIG: Dict[str, Any] = {
    "enabled": True,
    "enabled_roles": ["student", "expert", "admin"],
    "bot_name": "MoonGuide AI",
    "badge_label": "Hướng dẫn",
    "mascot_id": "preset:scifi_ai",
    "mascot_animation_enabled": True,
    "mascot_speed": 0.85,
    "welcome_message": (
        "Chào bạn! Mình là MoonGuide AI — trợ lý thông thái đồng hành toàn trang MoonLab. "
        "Chọn câu hỏi mẫu hoặc nhập điều bạn muốn hỏi nhé!"
    ),
    "quick_prompts_student": [
        "Điểm Overall IELTS trên MoonLab được tính và làm tròn ra sao?",
        "Khác nhau giữa chế độ Practice và Mock Exam là gì?",
        "Tôi mới vào thì nên làm gì đầu tiên?",
        "Làm sao xem giải thích câu sai và nhờ Chuyên gia chấm Writing?",
    ],
    "hourly_quota": 30,
    "max_response_words": 160,
    "custom_system_instructions": "",
}


def _clean_prompts(raw: Any, fallback: List[str]) -> List[str]:
    if not isinstance(raw, list):
        return list(fallback)
    cleaned = [str(x).strip()[:160] for x in raw if str(x).strip()]
    return cleaned[:4] if cleaned else list(fallback)


def validate_guide_config(raw: Dict[str, Any]) -> Dict[str, Any]:
    cfg = {**DEFAULT_SITE_GUIDE_CONFIG, **(raw or {})}
    roles = [r for r in (cfg.get("enabled_roles") or []) if r in ("student", "expert", "admin")]
    if not roles:
        roles = ["student"]
    mascot_id = str(cfg.get("mascot_id") or "preset:scifi_ai").strip()
    valid_ids = {m["id"] for m in list_all_mascots()}
    if mascot_id not in valid_ids and mascot_id not in BUILTIN_MASCOTS:
        mascot_id = "preset:scifi_ai"
    return {
        "enabled": bool(cfg.get("enabled", True)),
        "enabled_roles": roles,
        "bot_name": (str(cfg.get("bot_name") or "MoonGuide AI").strip() or "MoonGuide AI")[:40],
        "badge_label": str(cfg.get("badge_label") or "Hướng dẫn").strip()[:24],
        "mascot_id": mascot_id,
        "mascot_animation_enabled": bool(cfg.get("mascot_animation_enabled", True)),
        "mascot_speed": round(max(0.5, min(2.0, float(cfg.get("mascot_speed") or 0.85))), 2),
        "welcome_message": str(cfg.get("welcome_message") or DEFAULT_SITE_GUIDE_CONFIG["welcome_message"]).strip()[:400],
        "quick_prompts_student": _clean_prompts(cfg.get("quick_prompts_student"), DEFAULT_SITE_GUIDE_CONFIG["quick_prompts_student"]),
        "hourly_quota": max(5, min(200, int(cfg.get("hourly_quota") or 30))),
        "max_response_words": max(80, min(260, int(cfg.get("max_response_words") or 160))),
        "custom_system_instructions": str(cfg.get("custom_system_instructions") or "").strip()[:1200],
    }


def _is_redis_usable(rc: Any) -> bool:
    return rc is not None and type(rc).__name__ != "NullRedisCache" and hasattr(rc, "get")


def _load_guide_config_from_db() -> Dict[str, Any]:
    val = dict(DEFAULT_SITE_GUIDE_CONFIG)
    try:
        rows = db().table("system_settings").select("value").eq("key", SITE_GUIDE_SETTING_KEY).limit(1).execute().data or []
        if rows and isinstance(rows[0].get("value"), dict):
            val = validate_guide_config(rows[0]["value"])
    except Exception:
        pass
    return dict(val)


def get_guide_config_cached() -> Dict[str, Any]:
    cached = get_from_cache(SITE_GUIDE_CACHE_KEY)
    if cached is not None:
        return dict(cached)
    val = _load_guide_config_from_db()
    set_to_cache(SITE_GUIDE_CACHE_KEY, val, ttl_seconds=60)
    return dict(val)


def invalidate_guide_config_cache() -> None:
    set_to_cache(SITE_GUIDE_CACHE_KEY, None, ttl_seconds=0)


async def get_guide_config_with_redis(redis: Any) -> Dict[str, Any]:
    """Read Site Guide config via shared Redis (cross-worker) with local RAM fallback."""
    if _is_redis_usable(redis):
        try:
            raw = await redis.get(SITE_GUIDE_REDIS_KEY)
            if raw is not None:
                text = raw.decode("utf-8") if isinstance(raw, (bytes, bytearray)) else str(raw)
                parsed = json.loads(text)
                if isinstance(parsed, dict):
                    return {**DEFAULT_SITE_GUIDE_CONFIG, **parsed}
        except Exception:
            return get_guide_config_cached()

        val = _load_guide_config_from_db()
        set_to_cache(SITE_GUIDE_CACHE_KEY, val, ttl_seconds=60)
        try:
            await redis.set(SITE_GUIDE_REDIS_KEY, json.dumps(val, ensure_ascii=False), ex=60)
        except Exception:
            pass
        return dict(val)

    return get_guide_config_cached()


async def invalidate_guide_config_redis(redis: Any) -> None:
    """Clear both local process RAM cache and shared Redis key on save."""
    invalidate_guide_config_cache()
    if _is_redis_usable(redis) and hasattr(redis, "delete"):
        try:
            await redis.delete(SITE_GUIDE_REDIS_KEY)
        except Exception:
            pass


def save_guide_config(admin_id: str, body: Dict[str, Any]) -> Dict[str, Any]:
    """Validate and persist MoonGuide config into system_settings, invalidating cache."""
    validated = validate_guide_config(body)
    db().table("system_settings").upsert(
        {
            "key": SITE_GUIDE_SETTING_KEY,
            "value": validated,
            "updated_by": admin_id,
            "admin_role": "admin",
            "updated_at": datetime.now(timezone.utc).isoformat(),
        },
        on_conflict="key",
    ).execute()
    invalidate_guide_config_cache()
    return validated


def extract_public_guide_config(cfg: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "enabled": bool(cfg["enabled"]),
        "enabled_roles": list(cfg["enabled_roles"]),
        "bot_name": cfg["bot_name"],
        "badge_label": cfg["badge_label"],
        "mascot_id": cfg["mascot_id"],
        "mascot_url": resolve_mascot_url(cfg["mascot_id"], "preset:scifi_ai"),
        "mascot_animation_enabled": cfg["mascot_animation_enabled"],
        "mascot_speed": cfg["mascot_speed"],
        "welcome_message": cfg["welcome_message"],
        "quick_prompts_student": list(cfg["quick_prompts_student"]),
    }
