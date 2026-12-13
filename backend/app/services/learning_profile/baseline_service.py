"""Verified Baseline Provenance (BR-36), Auto-Lock on First BR-31 Valid Attempt & Placement Config."""
from datetime import datetime, timezone
import logging
from typing import Any, Dict, List, Optional

from app.core.domain_errors import InvalidRequestError
from app.db.supabase import db
from .common import (
    get_from_cache,
    invalidate_user_profile_cache,
    round_to_ielts_band,
    set_to_cache,
)
from .valid_study_day import is_valid_scored_band_attempt

logger = logging.getLogger(__name__)

VERIFIED_BASELINE_SOURCES = frozenset({"placement_test", "auto_first_valid", "admin_verified"})

DEFAULT_PLACEMENT_CONFIG: Dict[str, Any] = {
    "enabled": True,
    "retake_cooldown_days": 30,
    "listening_questions_target": 10,
    "reading_questions_target": 13,
    "min_answered_ratio": 0.5,
    "duration_minutes": 12,
    "auto_lock_first_valid_attempt": True,
}


def is_verified_baseline(source: Optional[str]) -> bool:
    """Only data-verified or admin-verified baselines count toward breakthrough deltas and official anchor."""
    return str(source or "") in VERIFIED_BASELINE_SOURCES


def validate_placement_config(raw: Any) -> Dict[str, Any]:
    if not isinstance(raw, dict):
        raise InvalidRequestError("Cấu hình placement_config phải là JSON object")
    merged = {**DEFAULT_PLACEMENT_CONFIG, **raw}

    def _int_bound(key: str, lo: int, hi: int) -> int:
        val = merged.get(key)
        if isinstance(val, bool) or not isinstance(val, (int, float)):
            raise InvalidRequestError(f"{key} phải là số nguyên")
        ival = int(val)
        if ival < lo or ival > hi:
            raise InvalidRequestError(f"{key} phải nằm trong [{lo}, {hi}]")
        return ival

    ratio = merged.get("min_answered_ratio")
    if isinstance(ratio, bool) or not isinstance(ratio, (int, float)):
        raise InvalidRequestError("min_answered_ratio phải là số thực")
    r_val = float(ratio)
    if r_val < 0.2 or r_val > 1.0:
        raise InvalidRequestError("min_answered_ratio phải nằm trong [0.2, 1.0]")

    return {
        "enabled": bool(merged.get("enabled", True)),
        "retake_cooldown_days": _int_bound("retake_cooldown_days", 1, 365),
        "listening_questions_target": _int_bound("listening_questions_target", 5, 20),
        "reading_questions_target": _int_bound("reading_questions_target", 5, 20),
        "min_answered_ratio": round(r_val, 2),
        "duration_minutes": _int_bound("duration_minutes", 5, 30),
        "auto_lock_first_valid_attempt": bool(merged.get("auto_lock_first_valid_attempt", True)),
    }


def get_placement_config_cached() -> Dict[str, Any]:
    cached = get_from_cache("placement_config")
    if cached is not None:
        return dict(cached)
    cfg = dict(DEFAULT_PLACEMENT_CONFIG)
    try:
        rows = db().table("system_settings").select("value").eq("key", "placement_config").limit(1).execute().data or []
        if rows and isinstance(rows[0].get("value"), dict):
            cfg = validate_placement_config(rows[0]["value"])
    except Exception:
        cfg = dict(DEFAULT_PLACEMENT_CONFIG)
    set_to_cache("placement_config", cfg, ttl_seconds=120)
    return dict(cfg)


def invalidate_placement_config_cache() -> None:
    set_to_cache("placement_config", None, ttl_seconds=0)


def lock_verified_baseline(
    user_id: str,
    *,
    overall_band: float,
    source: str,
    skill_bands: Optional[Dict[str, Optional[float]]] = None,
    verified_by: Optional[str] = None,
) -> Dict[str, Any]:
    """Persist verified baseline band & provenance into learner_profiles and bust profile caches."""
    if source not in VERIFIED_BASELINE_SOURCES:
        raise InvalidRequestError("Nguồn baseline xác thực không hợp lệ")
    rounded_overall = max(1.0, min(9.0, round_to_ielts_band(float(overall_band))))
    now_iso = datetime.now(timezone.utc).isoformat()
    payload: Dict[str, Any] = {
        "input_band": rounded_overall,
        "baseline_source": source,
        "baseline_verified_at": now_iso,
        "baseline_verified_by": verified_by,
    }
    for sk in ("listening", "reading", "writing", "speaking"):
        val = (skill_bands or {}).get(sk)
        if val is not None and float(val) > 0:
            payload[f"baseline_{sk}"] = max(1.0, min(9.0, round_to_ielts_band(float(val))))

    res = db().table("learner_profiles").update(payload).eq("user_id", user_id).execute()
    invalidate_user_profile_cache(user_id)
    return (res.data or [payload])[0]


def resolve_effective_baseline(
    user_id: str,
    goal: Dict[str, Any],
    enriched_attempts: List[Dict[str, Any]],
    current_bands: Dict[str, Any],
    quality_map: Optional[Dict[str, Dict[str, int]]] = None,
) -> Dict[str, Any]:
    """Auto-lock first BR-31 valid attempt baseline for unmeasured users and enrich provenance flags (BR-36)."""
    cfg = get_placement_config_cached()
    out = dict(goal)
    source = str(out.get("baseline_source") or ("legacy_self_reported" if out.get("input_band") is not None else "unmeasured"))

    if source == "unmeasured" and cfg.get("auto_lock_first_valid_attempt", True):
        valid_scored = [
            a for a in enriched_attempts
            if is_valid_scored_band_attempt(a, quality_map) and a.get("band") is not None and float(a["band"]) > 0
        ]
        if valid_scored:
            oldest_first = sorted(
                valid_scored,
                key=lambda a: str(a.get("submitted_at") or a.get("started_at") or ""),
            )
            first_skills: Dict[str, float] = {}
            for att in oldest_first:
                sk = str(att.get("skill") or "").lower()
                if sk in ("listening", "reading", "writing", "speaking") and sk not in first_skills:
                    first_skills[sk] = round_to_ielts_band(float(att["band"]))
            overall_cb = current_bands.get("overall") if isinstance(current_bands, dict) else None
            initial_overall = (
                round_to_ielts_band(float(overall_cb))
                if overall_cb is not None and float(overall_cb) > 0
                else round_to_ielts_band(sum(first_skills.values()) / max(1, len(first_skills)))
            )
            try:
                saved = lock_verified_baseline(
                    user_id,
                    overall_band=initial_overall,
                    source="auto_first_valid",
                    skill_bands=first_skills,
                )
                out["input_band"] = float(saved.get("input_band") or initial_overall)
                out["baseline_source"] = "auto_first_valid"
                out["baseline_verified_at"] = saved.get("baseline_verified_at")
                for sk, val in first_skills.items():
                    out[f"baseline_{sk}"] = val
                source = "auto_first_valid"
            except Exception as exc:
                logger.warning("Auto-lock baseline failed for %s: %s", user_id, exc)

    raw_inp = out.get("input_band")
    out["input_band"] = float(raw_inp) if raw_inp is not None else None
    out["baseline_source"] = source
    out["baseline_needs_calibration"] = source in ("unmeasured", "legacy_self_reported")
    out["placement_enabled"] = bool(cfg.get("enabled", True))
    return out


def compute_placement_eligibility(user_id: str, goal: Dict[str, Any], cfg: Optional[Dict[str, Any]] = None) -> tuple[bool, Optional[str], Optional[Dict[str, Any]]]:
    """Return (can_retake, next_retake_at_iso, latest_completed_session) honoring cooldown & unverified baseline."""
    conf = cfg or get_placement_config_cached()
    latest: Optional[Dict[str, Any]] = None
    try:
        rows = (
            db()
            .table("placement_sessions")
            .select("id, status, listening_raw, listening_total, listening_band, reading_raw, reading_total, reading_band, overall_band, irt_theta, breakdown, started_at, completed_at")
            .eq("learner_id", user_id)
            .eq("status", "completed")
            .order("completed_at", desc=True)
            .limit(1)
            .execute()
            .data
            or []
        )
        if rows:
            latest = rows[0]
    except Exception:
        latest = None

    if not conf.get("enabled", True):
        return False, None, latest

    source = str(goal.get("baseline_source") or "unmeasured")
    if latest is None or source in ("unmeasured", "legacy_self_reported"):
        return True, None, latest

    completed_raw = latest.get("completed_at") or latest.get("started_at")
    if not completed_raw:
        return True, None, latest
    try:
        from datetime import timedelta
        dt = datetime.fromisoformat(str(completed_raw).replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        unlock_dt = dt + timedelta(days=int(conf.get("retake_cooldown_days", 30)))
        now_utc = datetime.now(timezone.utc)
        if now_utc >= unlock_dt:
            return True, None, latest
        return False, unlock_dt.isoformat(), latest
    except Exception:
        return True, None, latest
