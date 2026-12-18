"""Kiểm tra hợp lệ cấu hình đánh giá gợi ý và danh sách UUID loại trừ trước khi lưu system_settings."""
from datetime import datetime
from typing import Any, Optional
from uuid import UUID

from app.core.domain_errors import InvalidRequestError

TRACKING_KEY = "recommendation_tracking"
EXPERIMENT_KEY = "experiment_config"
EXCLUDED_LEARNERS_KEY = "evaluation_excluded_learners"
REC_EVAL_SETTINGS = (TRACKING_KEY, EXPERIMENT_KEY, EXCLUDED_LEARNERS_KEY)
MAX_EXCLUDED_LEARNERS = 500
VALID_ACTIVES = ("none", "aa", "mrt", "rct")
_EXP_REQUIRED_STR_KEYS = ("aa_key", "mrt_key", "rct_key", "consent_version")
_EXP_ALLOWED_KEYS = {"active", "p_treatment", "starts_at", "ends_at", *_EXP_REQUIRED_STR_KEYS}

# Khoá cache Redis của dashboard Admin (TTL 60s), xoá ngay khi lưu 3 khoá cấu hình liên quan.
REC_EVAL_CACHE_KEYS = tuple(
    f"admin:rec-eval:v1:{section}:{days}"
    for section in ("overview", "funnel", "funnel_next_step", "funnel_roadmap", "experiments", "personalization")
    for days in (7, 30, 90)
)


def validate_recommendation_tracking(raw: Any) -> dict[str, bool]:
    """Chỉ nhận dict có đúng một khoá boolean logging_enabled."""
    if not isinstance(raw, dict) or set(raw.keys()) != {"logging_enabled"}:
        raise InvalidRequestError("recommendation_tracking chỉ được chứa đúng khoá 'logging_enabled'")
    val = raw["logging_enabled"]
    if type(val) is not bool:
        raise InvalidRequestError("'logging_enabled' phải là kiểu boolean (true/false)")
    return {"logging_enabled": val}


def _parse_tz_iso(raw: Any, field: str) -> Optional[datetime]:
    if raw is None or raw == "":
        return None
    if not isinstance(raw, str):
        raise InvalidRequestError(f"'{field}' phải là chuỗi thời gian ISO có múi giờ hoặc null")
    try:
        dt = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError as exc:
        raise InvalidRequestError(f"'{field}' không đúng định dạng ISO-8601") from exc
    if dt.tzinfo is None or dt.utcoffset() is None:
        raise InvalidRequestError(f"'{field}' bắt buộc phải có múi giờ (ví dụ '+07:00' hoặc 'Z')")
    return dt


def validate_experiment_config(raw: Any) -> dict[str, Any]:
    """Kiểm tra toàn bộ ràng buộc an toàn cho cấu hình thực nghiệm A/A, MRT, RCT."""
    if not isinstance(raw, dict):
        raise InvalidRequestError("experiment_config phải là JSON object")
    unknown = set(raw.keys()) - _EXP_ALLOWED_KEYS
    if unknown:
        raise InvalidRequestError(f"experiment_config chứa khoá không hợp lệ: {', '.join(sorted(unknown))}")

    active = raw.get("active")
    if not isinstance(active, str) or active not in VALID_ACTIVES:
        raise InvalidRequestError(f"'active' phải thuộc {VALID_ACTIVES}")

    p_raw = raw.get("p_treatment")
    if isinstance(p_raw, bool) or not isinstance(p_raw, (int, float)) or not (0.0 < float(p_raw) < 1.0):
        raise InvalidRequestError("'p_treatment' phải là số thực nằm trong khoảng (0, 1)")

    cleaned: dict[str, Any] = {"active": active, "p_treatment": float(p_raw)}
    for k in _EXP_REQUIRED_STR_KEYS:
        v = raw.get(k)
        if not isinstance(v, str) or not v.strip():
            raise InvalidRequestError(f"'{k}' phải là chuỗi không rỗng")
        cleaned[k] = v.strip()

    start_raw, end_raw = raw.get("starts_at"), raw.get("ends_at")
    start_dt = _parse_tz_iso(start_raw, "starts_at")
    end_dt = _parse_tz_iso(end_raw, "ends_at")
    if start_dt is not None and end_dt is not None and end_dt <= start_dt:
        raise InvalidRequestError("'ends_at' phải lớn hơn 'starts_at'")

    cleaned["starts_at"] = start_raw if start_dt is not None else None
    cleaned["ends_at"] = end_raw if end_dt is not None else None
    return cleaned


def validate_evaluation_excluded_learners(raw: Any) -> list[str]:
    """Kiểm tra mảng UUID learner nội bộ cần loại khỏi dashboard (tối đa 500 phần tử)."""
    if not isinstance(raw, list):
        raise InvalidRequestError("evaluation_excluded_learners phải là mảng JSON chứa các UUID")
    if len(raw) > MAX_EXCLUDED_LEARNERS:
        raise InvalidRequestError(f"Danh sách loại trừ tối đa {MAX_EXCLUDED_LEARNERS} UUID")
    out: list[str] = []
    seen: set[str] = set()
    for item in raw:
        if not isinstance(item, str):
            raise InvalidRequestError("Mỗi phần tử trong evaluation_excluded_learners phải là chuỗi UUID hợp lệ")
        try:
            norm = str(UUID(item.strip()))
        except ValueError as exc:
            raise InvalidRequestError(f"UUID không hợp lệ trong danh sách loại trừ: {item!r}") from exc
        if norm not in seen:
            seen.add(norm)
            out.append(norm)
    return out
