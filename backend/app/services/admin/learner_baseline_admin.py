"""Admin Verified Baseline Calibration Service (/admin/users)."""
from datetime import datetime, timezone
from typing import Any, Dict, Optional

from app.core.domain_errors import InvalidRequestError, NotFoundError
from app.db.supabase import db
from app.services.admin.staff_accounts import write_audit
from app.services.learner_journey.next_step_builder import compute_current_bands
from app.services.learning_profile.common import (
    clear_admin_analytics_cache,
    get_user_attempts,
    invalidate_user_profile_cache,
    round_to_ielts_band,
)
from app.services.learning_profile.valid_study_day import enrich_attempts_with_quality, load_attempt_quality_map

VALID_MODES = ("sync_br12", "set_verified", "reset_unmeasured")
SKILLS = ("listening", "reading", "writing", "speaking")


def calibrate_learner_baseline(
    admin_id: str,
    user_id: str,
    mode: str,
    reason: str,
    input_band: Optional[float] = None,
) -> Dict[str, Any]:
    clean_reason = (reason or "").strip()
    if len(clean_reason) < 5:
        raise InvalidRequestError("Vui lòng nhập lý do hiệu chỉnh (tối thiểu 5 ký tự)")
    if mode not in VALID_MODES:
        raise InvalidRequestError("mode phải là sync_br12, set_verified hoặc reset_unmeasured")

    existing = (
        db()
        .table("learner_profiles")
        .select("user_id, input_band, baseline_source, baseline_listening, baseline_reading, baseline_writing, baseline_speaking, baseline_verified_at")
        .eq("user_id", user_id)
        .limit(1)
        .execute()
        .data
        or []
    )
    if not existing:
        raise NotFoundError("Hồ sơ học viên không tồn tại")
    before = existing[0]
    now_iso = datetime.now(timezone.utc).isoformat()

    if mode == "reset_unmeasured":
        payload: Dict[str, Any] = {
            "input_band": None,
            "baseline_source": "unmeasured",
            "baseline_listening": None,
            "baseline_reading": None,
            "baseline_writing": None,
            "baseline_speaking": None,
            "baseline_verified_at": None,
            "baseline_verified_by": None,
        }
    elif mode == "set_verified":
        if input_band is None or float(input_band) < 1.0 or float(input_band) > 9.0:
            raise InvalidRequestError("input_band phải nằm trong khoảng 1.0 đến 9.0")
        rounded = round_to_ielts_band(float(input_band))
        payload = {
            "input_band": rounded,
            "baseline_source": "admin_verified",
            "baseline_verified_at": now_iso,
            "baseline_verified_by": admin_id,
        }
    else:  # sync_br12
        attempts = get_user_attempts(user_id)
        qmap = load_attempt_quality_map(user_id, attempts)
        enriched = enrich_attempts_with_quality(attempts, qmap)
        cb = compute_current_bands(user_id, enriched).get("current_bands") or {}
        measured_skills = {sk: round_to_ielts_band(float(cb[sk]["band"])) for sk in SKILLS if (cb.get(sk) or {}).get("band") is not None and float(cb[sk]["band"]) > 0}
        if not measured_skills:
            raise InvalidRequestError("Học viên chưa có bài thi hợp lệ BR-28 nào để đồng bộ Baseline")
        overall = (
            round_to_ielts_band(float(cb["overall"]))
            if cb.get("overall") is not None and float(cb["overall"]) > 0
            else round_to_ielts_band(sum(measured_skills.values()) / len(measured_skills))
        )
        payload = {
            "input_band": overall,
            "baseline_source": "admin_verified",
            "baseline_listening": measured_skills.get("listening"),
            "baseline_reading": measured_skills.get("reading"),
            "baseline_writing": measured_skills.get("writing"),
            "baseline_speaking": measured_skills.get("speaking"),
            "baseline_verified_at": now_iso,
            "baseline_verified_by": admin_id,
        }

    res = db().table("learner_profiles").update(payload).eq("user_id", user_id).execute().data or [payload]
    write_audit(
        admin_id,
        f"calibrate_learner_baseline_{mode}",
        "learner_profiles",
        user_id,
        before=before,
        after={**payload, "reason": clean_reason},
    )
    invalidate_user_profile_cache(user_id)
    clear_admin_analytics_cache()
    return res[0]
