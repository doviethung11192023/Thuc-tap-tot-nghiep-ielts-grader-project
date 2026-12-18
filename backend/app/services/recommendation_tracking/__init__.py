"""Dịch vụ ghi nhận hiển thị gợi ý, đồng thuận tham gia và thực nghiệm đánh giá Tầng 3–4."""
from .attempt_attribution import attach_rec_to_open_attempt, resolve_rec_attribution
from .control_arm_picker import pick_mrt_control_suggestions
from .default_curriculum_b1 import build_b1_next_step_suggestions, build_b1_roadmap_tests, select_b1_tests
from .experiment_assigner import (
    apply_next_step_experiment,
    apply_roadmap_experiment,
    assign_mrt_arm,
    assign_rct_arm,
)
from .experiment_settings import clear_experiment_settings_cache, get_effective_experiment, get_experiment_config
from .impression_id_builder import impression_id, list_hash, normalize_items, vn_today_iso
from .impression_logger import attach_roadmap_links, flush_pending_writes, log_impression
from .research_consent_service import get_active_consent_row, get_consent_status, update_consent
from .tracking_settings import clear_tracking_settings_cache, is_logging_enabled

__all__ = [
    "apply_next_step_experiment",
    "apply_roadmap_experiment",
    "assign_mrt_arm",
    "assign_rct_arm",
    "attach_rec_to_open_attempt",
    "attach_roadmap_links",
    "build_b1_next_step_suggestions",
    "build_b1_roadmap_tests",
    "clear_experiment_settings_cache",
    "clear_tracking_settings_cache",
    "flush_pending_writes",
    "get_active_consent_row",
    "get_consent_status",
    "get_effective_experiment",
    "get_experiment_config",
    "impression_id",
    "is_logging_enabled",
    "list_hash",
    "log_impression",
    "normalize_items",
    "pick_mrt_control_suggestions",
    "resolve_rec_attribution",
    "select_b1_tests",
    "update_consent",
    "vn_today_iso",
]
