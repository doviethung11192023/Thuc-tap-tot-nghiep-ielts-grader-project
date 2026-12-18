"""Quản lý đồng thuận tham gia nghiên cứu (opt-in / rút lui) trên DB và trạng thái thực nghiệm."""
import logging
from datetime import datetime, timezone
from typing import Any, Optional
from uuid import UUID

from app.core.domain_errors import ForbiddenError, InvalidRequestError
from app.db.supabase import db

from .experiment_settings import get_effective_experiment

logger = logging.getLogger(__name__)


def _is_valid_uuid(val: str) -> bool:
    try:
        UUID(str(val))
        return True
    except Exception:
        return False


def _require_learner(user_id: str) -> None:
    if not _is_valid_uuid(user_id):
        raise ForbiddenError("Chỉ tài khoản Learner mới tham gia được nghiên cứu")
    rows = db().table("learner_profiles").select("user_id").eq("user_id", user_id).limit(1).execute().data
    if not rows:
        raise ForbiddenError("Chỉ tài khoản Learner mới tham gia được nghiên cứu")


def _fetch_consent_row(user_id: str) -> Optional[dict[str, Any]]:
    try:
        rows = (
            db()
            .table("research_consents")
            .select("learner_id, consent_version, consented_at, withdrawn_at")
            .eq("learner_id", user_id)
            .limit(1)
            .execute()
            .data
            or []
        )
        return rows[0] if rows else None
    except Exception as exc:
        logger.warning("Không đọc được research_consents cho user=%s (fail-safe): %s", user_id, exc)
        return None


def get_active_consent_row(user_id: str, consent_version: str) -> Optional[dict[str, Any]]:
    """Trả về dòng đồng thuận đang hiệu lực (chưa rút, khớp version); ngược lại trả None."""
    row = _fetch_consent_row(user_id)
    if not row:
        return None
    if not row.get("consented_at") or row.get("withdrawn_at") is not None:
        return None
    if str(row.get("consent_version") or "") != consent_version:
        return None
    return row


def get_consent_status(user_id: str, now: Optional[datetime] = None) -> dict[str, Any]:
    """Trả trạng thái đồng thuận của learner (tuyệt đối không trả nhánh arm)."""
    eff = get_effective_experiment(now)
    row = _fetch_consent_row(user_id)
    if not row:
        status = "none"
    elif row.get("withdrawn_at") is not None:
        status = "withdrawn"
    elif row.get("consented_at") and str(row.get("consent_version") or "") == eff["consent_version"]:
        status = "consented"
    else:
        status = "none"

    return {
        "status": status,
        "consent_version": eff["consent_version"],
        "experiment_active": eff["effective_active"] != "none",
    }


def update_consent(
    user_id: str,
    action: str,
    consent_version: str,
    now: Optional[datetime] = None,
) -> dict[str, Any]:
    """Cập nhật đồng ý (accept) hoặc rút lui (withdraw) và đồng bộ experiment_assignments."""
    _require_learner(user_id)
    eff = get_effective_experiment(now)
    if action not in ("accept", "withdraw"):
        raise InvalidRequestError("Hành động đồng ý chỉ nhận 'accept' hoặc 'withdraw'")
    if consent_version != eff["consent_version"]:
        raise InvalidRequestError("Phiên bản phiếu đồng ý không khớp cấu hình hiện tại")

    now_iso = (now or datetime.now(timezone.utc)).isoformat()
    if action == "accept":
        db().table("research_consents").upsert(
            {
                "learner_id": user_id,
                "consent_version": consent_version,
                "consented_at": now_iso,
                "withdrawn_at": None,
                "updated_at": now_iso,
            },
            on_conflict="learner_id",
        ).execute()
        if eff["effective_active"] == "rct" and eff["experiment_key"]:
            from .experiment_assigner import ensure_rct_assignment

            ensure_rct_assignment(user_id, eff["experiment_key"], eff["p_treatment"], now_iso)
    else:
        existing = _fetch_consent_row(user_id)
        if existing:
            db().table("research_consents").update(
                {"withdrawn_at": now_iso, "updated_at": now_iso}
            ).eq("learner_id", user_id).execute()
        else:
            db().table("research_consents").upsert(
                {
                    "learner_id": user_id,
                    "consent_version": consent_version,
                    "consented_at": now_iso,
                    "withdrawn_at": now_iso,
                    "updated_at": now_iso,
                },
                on_conflict="learner_id",
            ).execute()
        db().table("experiment_assignments").update(
            {"withdrawn_at": now_iso}
        ).eq("learner_id", user_id).execute()

    return get_consent_status(user_id, now=now)
