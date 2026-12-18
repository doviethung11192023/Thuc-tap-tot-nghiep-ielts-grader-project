"""Service điều phối 4 endpoint trang Admin Đánh giá gợi ý & cá nhân hoá."""
from datetime import datetime, timedelta, timezone
from typing import Any, Optional

from app.core.domain_errors import InvalidRequestError
from app.services.recommendation_tracking.experiment_settings import get_effective_experiment
from app.services.recommendation_tracking.tracking_settings import get_tracking_settings

from .evaluation_data_readers import (
    VALID_DAYS,
    get_excluded_learner_ids,
    read_assignments,
    read_attributed_attempts,
    read_consents,
    read_current_targets,
    read_goal_history,
    read_impressions,
    read_learner_window_attempts,
)
from .evaluation_snapshot_reader import load_evaluation_snapshot
from .experiment_aggregator import aggregate_experiments
from .funnel_aggregator import aggregate_funnel
from .personalization_aggregator import aggregate_personalization

VALID_ENGINES = ("all", "next_step", "roadmap")


def validate_days(days: int) -> int:
    if days not in VALID_DAYS:
        raise InvalidRequestError(f"Tham số 'days' phải thuộc {VALID_DAYS}")
    return days


def build_data_note(n_learners: int, logging_enabled: bool) -> Optional[str]:
    """Sinh cảnh báo trung thực về quy mô tài khoản nội bộ và trạng thái cờ ghi log."""
    notes: list[str] = []
    if n_learners < 30:
        notes.append(
            "Dữ liệu hiện chủ yếu từ tài khoản nội bộ; chỉ dùng để kiểm tra hệ thống, không phải bằng chứng hiệu quả với người học."
        )
    if not logging_enabled:
        notes.append("Ghi log đang tắt; số liệu chỉ gồm giai đoạn đã bật.")
    return " ".join(notes) if notes else None


def _window_bounds(days: int) -> tuple[datetime, datetime, str]:
    now = datetime.now(timezone.utc)
    since = now - timedelta(days=days)
    return since, now, since.isoformat()


def get_overview(days: int = 30) -> dict[str, Any]:
    validate_days(days)
    _, _, since_iso = _window_bounds(days)
    excluded = get_excluded_learner_ids()
    impressions, trunc_imp = read_impressions(since_iso, excluded)
    tracking = get_tracking_settings()
    exp_cfg = get_effective_experiment()
    n_learners = len({str(r["learner_id"]) for r in impressions if r.get("learner_id")})
    return {
        "window_days": days,
        "truncated": trunc_imp,
        "excluded_count": len(excluded),
        "flags": {"recommendation_tracking": tracking, "experiment_config": exp_cfg},
        "counts": {"impressions": len(impressions), "learners": n_learners},
        "snapshot": load_evaluation_snapshot(),
        "data_note": build_data_note(n_learners, bool(tracking.get("logging_enabled"))),
    }


def get_funnel(days: int = 30, engine: str = "all") -> dict[str, Any]:
    validate_days(days)
    if engine not in VALID_ENGINES:
        raise InvalidRequestError(f"Tham số 'engine' phải thuộc {VALID_ENGINES}")
    since_dt, now_dt, since_iso = _window_bounds(days)
    excluded = get_excluded_learner_ids()
    impressions, trunc_imp = read_impressions(since_iso, excluded)
    imp_ids = {str(r["id"]) for r in impressions if r.get("id")}
    learner_ids = sorted({str(r["learner_id"]) for r in impressions if r.get("learner_id")})
    att_attributed, trunc_attr = read_attributed_attempts(imp_ids, excluded)
    att_window, trunc_win = read_learner_window_attempts(learner_ids, since_dt, now_dt + timedelta(days=7))
    tracking = get_tracking_settings()
    all_learners = len(learner_ids)
    return {
        "window_days": days,
        "engine": engine,
        "truncated": trunc_imp or trunc_attr or trunc_win,
        "excluded_count": len(excluded),
        "logging_enabled": bool(tracking.get("logging_enabled")),
        **aggregate_funnel(impressions, att_attributed, att_window, engine_filter=engine),
        "data_note": build_data_note(all_learners, bool(tracking.get("logging_enabled"))),
    }


def get_experiments(days: int = 30) -> dict[str, Any]:
    validate_days(days)
    _, _, since_iso = _window_bounds(days)
    excluded = get_excluded_learner_ids()
    impressions, trunc_imp = read_impressions(since_iso, excluded)
    consents, trunc_con = read_consents(excluded)
    assignments, trunc_asg = read_assignments(excluded)
    tracking = get_tracking_settings()
    exp_cfg = get_effective_experiment()
    n_learners = len({str(r["learner_id"]) for r in impressions if r.get("learner_id")})
    return {
        "window_days": days,
        "truncated": trunc_imp or trunc_con or trunc_asg,
        "excluded_count": len(excluded),
        "flags": {"recommendation_tracking": tracking, "experiment_config": exp_cfg},
        **aggregate_experiments(impressions, consents, assignments, expected_p=float(exp_cfg.get("p_treatment", 0.5))),
        "data_note": build_data_note(n_learners, bool(tracking.get("logging_enabled"))),
    }


def get_personalization(days: int = 30) -> dict[str, Any]:
    validate_days(days)
    _, _, since_iso = _window_bounds(days)
    excluded = get_excluded_learner_ids()
    impressions, trunc_imp = read_impressions(since_iso, excluded)
    goal_history, trunc_gh = read_goal_history(since_iso, excluded)
    current_targets, trunc_ct = read_current_targets(excluded)
    tracking = get_tracking_settings()
    n_learners = len({str(r["learner_id"]) for r in impressions if r.get("learner_id")})
    return {
        "window_days": days,
        "truncated": trunc_imp or trunc_gh or trunc_ct,
        "excluded_count": len(excluded),
        "logging_enabled": bool(tracking.get("logging_enabled")),
        **aggregate_personalization(impressions, goal_history, current_targets),
        "data_note": build_data_note(n_learners, bool(tracking.get("logging_enabled"))),
    }
