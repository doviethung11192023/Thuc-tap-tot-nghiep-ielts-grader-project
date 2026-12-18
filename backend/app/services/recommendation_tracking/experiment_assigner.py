"""Gán nhánh thực nghiệm tất định theo hash (A/A, MRT, RCT) và áp đối chứng fail-safe."""
import hashlib
import logging
from typing import Any, Callable, Optional

from app.db.supabase import db
from app.services.learner_journey.journey_constants import LR_SKILLS

from .control_arm_picker import pick_mrt_control_suggestions
from .default_curriculum_b1 import (
    B1_NEUTRAL_REASON,
    build_b1_next_step_suggestions,
    build_b1_roadmap_tests,
    select_b1_tests,
)
from .experiment_settings import get_effective_experiment
from .impression_id_builder import vn_today_iso
from .research_consent_service import get_active_consent_row

logger = logging.getLogger(__name__)


def hash_unit_float(seed_str: str) -> float:
    """Ánh xạ chuỗi thành số đều trong [0, 1) từ 32 bit đầu SHA-256 để gán nhánh kiểm toán được."""
    digest_hex = hashlib.sha256(seed_str.encode("utf-8")).hexdigest()
    return int(digest_hex[:8], 16) / (2**32)


def assign_arm_from_seed(seed_str: str, p_treatment: float = 0.5) -> str:
    """Trả 'treatment' nếu hash < p_treatment, ngược lại 'control'."""
    return "treatment" if hash_unit_float(seed_str) < p_treatment else "control"


def assign_mrt_arm(mrt_key: str, learner_id: str, vn_date: str, p_treatment: float = 0.5) -> str:
    """Gán nhánh MRT tất định theo (mrt_key, learner_id, ngày VN)."""
    return assign_arm_from_seed(f"{mrt_key}|{learner_id}|{vn_date}", p_treatment)


def assign_rct_arm(rct_key: str, learner_id: str, p_treatment: float = 0.5) -> str:
    """Gán nhánh RCT tất định 1 lần theo (rct_key, learner_id)."""
    return assign_arm_from_seed(f"{rct_key}|{learner_id}", p_treatment)


def ensure_rct_assignment(
    user_id: str,
    rct_key: str,
    p_treatment: float,
    consent_at: str,
) -> Optional[str]:
    """Đọc hoặc ghi cố định 1 dòng experiment_assignments cho RCT (lỗi DB -> None fail-safe)."""
    try:
        rows = (
            db()
            .table("experiment_assignments")
            .select("arm, withdrawn_at")
            .eq("learner_id", user_id)
            .eq("experiment_key", rct_key)
            .limit(1)
            .execute()
            .data
            or []
        )
        if rows:
            if rows[0].get("withdrawn_at") is not None:
                return None
            return str(rows[0]["arm"])

        arm = assign_rct_arm(rct_key, user_id, p_treatment)
        db().table("experiment_assignments").upsert(
            {
                "learner_id": user_id,
                "experiment_key": rct_key,
                "arm": arm,
                "consent_at": consent_at,
                "withdrawn_at": None,
            },
            on_conflict="learner_id,experiment_key",
            ignore_duplicates=True,
        ).execute()
        return arm
    except Exception as exc:
        logger.warning("Không đọc/lưu được experiment_assignments cho user=%s: %s", user_id, exc)
        return None


def apply_next_step_experiment(
    user_id: str,
    result: dict[str, Any],
    data: Any,
) -> tuple[dict[str, Any], Optional[str], Optional[str]]:
    """Áp A/A, MRT hoặc RCT vào output Engine A cho learner đã đồng ý; ngược lại giữ nguyên."""
    eff = get_effective_experiment(getattr(data, "now", None))
    active = eff["effective_active"]
    exp_key = eff["experiment_key"]
    if active == "none" or not exp_key or not result.get("suggestions"):
        return result, None, None

    consent = get_active_consent_row(user_id, eff["consent_version"])
    if not consent:
        return result, None, None

    day_key = vn_today_iso(getattr(data, "now", None))
    p_treat = eff["p_treatment"]

    if active == "aa":
        arm = assign_mrt_arm(exp_key, user_id, day_key, p_treat)
        return result, exp_key, arm

    if active == "mrt":
        priority_skill = result.get("priority_skill")
        if priority_skill not in LR_SKILLS:
            return result, None, None
        arm = assign_mrt_arm(exp_key, user_id, day_key, p_treat)
        if arm == "treatment":
            return result, exp_key, "treatment"
        ctrl = pick_mrt_control_suggestions(priority_skill, data, f"{exp_key}|{user_id}|{day_key}")
        if not ctrl:
            # Không đủ phần đề hợp lệ cho đối chứng -> giữ danh sách thật, arm=None để không tính quyết định MRT.
            return result, exp_key, None
        return {**result, "suggestions": ctrl}, exp_key, "control"

    arm = ensure_rct_assignment(user_id, exp_key, p_treat, str(consent["consented_at"]))
    if arm is None:
        return result, None, None
    if arm == "treatment":
        return result, exp_key, "treatment"

    b1_tests = select_b1_tests(data.catalog, data.attempts, limit=3)
    patched = {
        **result,
        "suggestions": build_b1_next_step_suggestions(b1_tests),
        "weak_spot": None,
        "reason": B1_NEUTRAL_REASON,
    }
    return patched, exp_key, "control"


def apply_roadmap_experiment(
    user_id: str,
    roadmap_bundle: dict[str, Any],
    attempts: list[dict[str, Any]],
    catalog_loader: Callable[[], list[dict[str, Any]]],
) -> tuple[dict[str, Any], Optional[str], Optional[str]]:
    """Áp RCT cho Engine B (Lộ trình cá nhân); các chế độ khác (kể cả MRT) giữ nguyên."""
    eff = get_effective_experiment()
    if eff["effective_active"] != "rct" or not eff["experiment_key"]:
        return roadmap_bundle, None, None

    consent = get_active_consent_row(user_id, eff["consent_version"])
    if not consent:
        return roadmap_bundle, None, None

    exp_key = eff["experiment_key"]
    arm = ensure_rct_assignment(user_id, exp_key, eff["p_treatment"], str(consent["consented_at"]))
    if arm is None:
        return roadmap_bundle, None, None
    if arm == "treatment":
        return roadmap_bundle, exp_key, "treatment"

    b1_tests = select_b1_tests(catalog_loader(), attempts, limit=3)
    roadmap_copy = dict(roadmap_bundle.get("roadmap") or {})
    roadmap_copy["recommended_tests"] = build_b1_roadmap_tests(b1_tests)
    roadmap_copy["priority_reason"] = B1_NEUTRAL_REASON
    return {**roadmap_bundle, "roadmap": roadmap_copy}, exp_key, "control"
