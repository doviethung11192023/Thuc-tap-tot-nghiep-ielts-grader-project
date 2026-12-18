"""Kiểm thử nhánh đối chứng MRT, giáo trình B1 cho RCT và hồi quy khi active='none'."""
from unittest.mock import patch

# Import learning_profile trước để tránh vòng lặp import sẵn có khi chạy riêng file test.
import app.services.learning_profile  # noqa: F401
from app.services.learner_journey import next_step_builder
from app.services.learner_journey.next_step_rules import JourneyInputs, build_next_step
from app.services.learning_profile import common as lp_common
from app.services.learning_profile import overview_aggregator
from app.services.learning_profile import roadmap_aggregator
from app.services.recommendation_tracking import (
    clear_experiment_settings_cache,
    clear_tracking_settings_cache,
    control_arm_picker,
    experiment_assigner,
    experiment_settings,
    flush_pending_writes,
    research_consent_service,
    select_b1_tests,
    tracking_settings,
)
from tests.fake_supabase import FakeSupabase
from tests.learner_journey_fixtures import NOW, attempt, bands_attempts, inputs, lr_test

L1 = "11111111-1111-4111-8111-111111111111"


def _setup_fake(monkeypatch, exp_cfg: dict, consented: bool = True) -> FakeSupabase:
    clear_tracking_settings_cache()
    clear_experiment_settings_cache()
    consents = (
        [{"learner_id": L1, "consent_version": "v1", "consented_at": "2026-12-19T00:00:00+00:00", "withdrawn_at": None}]
        if consented
        else []
    )
    fake = FakeSupabase(
        system_settings=[
            {"key": "recommendation_tracking", "value": {"logging_enabled": True}},
            {"key": "experiment_config", "value": exp_cfg},
        ],
        research_consents=consents,
        experiment_assignments=[],
        recommendation_impressions=[],
        learner_profiles=[{"user_id": L1}],
    )
    for mod in (tracking_settings, experiment_settings, research_consent_service, experiment_assigner):
        monkeypatch.setattr(mod, "db", lambda: fake)
    monkeypatch.setattr("app.services.recommendation_tracking.impression_logger.db", lambda: fake)
    return fake


def test_mrt_control_arm_pool_recency_shape_and_empty_fallback(monkeypatch):
    # Catalog đọc có 2 đề -> 6 phần đề; R0 mới làm hôm qua nên phải đứng sau R1 chưa làm trong 14 ngày
    catalog = [lr_test("R0", "reading"), lr_test("R1", "reading")]
    atts = [attempt("reading", 5.5, days=1, test_id="R0")]
    data = JourneyInputs(goal={"target_overall": 7.0}, attempts=atts, now=NOW, catalog=catalog)

    c1 = control_arm_picker.pick_mrt_control_suggestions("reading", data, "mrt_v1|u|2026-12-19")
    c2 = control_arm_picker.pick_mrt_control_suggestions("reading", data, "mrt_v1|u|2026-12-19")
    assert c1 == c2 and len(c1) == 3
    expected_keys = {"kind", "skill", "test_id", "test_title", "mode", "parts", "question_type", "predicted_correct", "last_done_at"}
    assert all(set(it.keys()) == expected_keys for it in c1)
    assert all(it["skill"] == "reading" and it["test_id"] == "R1" and it["predicted_correct"] is None for it in c1)

    # Nếu không có phần đề hợp lệ nào cho đối chứng -> trả lại treatment, ghi arm=None
    _setup_fake(monkeypatch, {"active": "mrt", "mrt_key": "mrt_v1", "p_treatment": 0.0, "consent_version": "v1"})
    empty_sec = [{"id": "X0", "title": "X0", "skill": "reading", "allowed_mode": "practice", "sections": [{"order_no": 1, "questions": []}]}]
    res, exp_k, arm = experiment_assigner.apply_next_step_experiment(
        L1,
        {"goal_set": True, "priority_skill": "reading", "suggestions": [{"kind": "test", "test_id": "X0"}]},
        JourneyInputs(goal={"target_overall": 7.0}, attempts=[], now=NOW, catalog=empty_sec),
    )
    assert exp_k == "mrt_v1" and arm is None and res["suggestions"][0]["test_id"] == "X0"


def test_b1_curriculum_hand_calculated_interleave_and_skip_done():
    catalog = [
        {"id": "R1", "title": "R1", "skill": "reading", "allowed_mode": "practice", "created_at": "2026-10-01"},
        {"id": "L1", "title": "L1", "skill": "listening", "allowed_mode": "practice", "created_at": "2026-10-01"},
        {"id": "L2", "title": "L2", "skill": "listening", "allowed_mode": "both", "created_at": "2026-10-02"},
    ]
    atts = [attempt("listening", 6.0, days=2, test_id="L1")]
    picked = select_b1_tests(catalog, atts, limit=3)
    assert [t["id"] for t in picked] == ["R1", "L2"]


def test_rct_control_applies_b1_to_both_engines_while_mrt_leaves_roadmap_alone(monkeypatch):
    catalog = [
        {"id": "L1", "title": "L1", "skill": "listening", "allowed_mode": "practice", "created_at": "2026-10-01", "duration_min": 30},
        {"id": "R1", "title": "R1", "skill": "reading", "allowed_mode": "practice", "created_at": "2026-10-01", "duration_min": 60},
        {"id": "W1", "title": "W1", "skill": "writing", "allowed_mode": "practice", "created_at": "2026-10-01", "duration_min": 60},
    ]
    sample_roadmap = {
        "skill_diagnostics": {"reading": {"current_band": 5.5, "gap": 1.5, "attempts_count": 2}},
        "roadmap": {
            "priority_skill": "reading", "priority_reason": "Cá nhân", "weakest_area": "TFNG",
            "evidence_summary": "50%", "weekly_pacing": {"days_remaining": 20},
            "recommended_tests": [{"id": "custom-1", "action_type": "link", "link": "/custom"}],
        },
    }

    # Khi MRT: Engine B hoàn toàn giữ nguyên
    _setup_fake(monkeypatch, {"active": "mrt", "mrt_key": "mrt_v1", "p_treatment": 0.0, "consent_version": "v1"})
    rm_mrt, exp_m, arm_m = experiment_assigner.apply_roadmap_experiment(L1, sample_roadmap, [], lambda: catalog)
    assert exp_m is None and arm_m is None and rm_mrt == sample_roadmap

    # Khi RCT p_treatment=0.0 (chắc chắn control): cả 2 engine đều ra B1
    _setup_fake(monkeypatch, {"active": "rct", "rct_key": "rct_v1", "p_treatment": 0.0, "consent_version": "v1"})
    d = JourneyInputs(goal={"target_overall": 7.0}, attempts=[], now=NOW, catalog=catalog)
    ns_out, exp_a, arm_a = experiment_assigner.apply_next_step_experiment(L1, {"priority_skill": "reading", "suggestions": [{"id": "X"}]}, d)
    rm_out, exp_b, arm_b = experiment_assigner.apply_roadmap_experiment(L1, sample_roadmap, [], lambda: catalog)
    assert (exp_a, arm_a) == ("rct_v1", "control") and (exp_b, arm_b) == ("rct_v1", "control")
    assert [s["test_id"] for s in ns_out["suggestions"]] == ["L1", "R1", "W1"]
    assert [t["id"] for t in rm_out["roadmap"]["recommended_tests"]] == ["L1", "R1", "W1"]
    assert "rec=" not in rm_out["roadmap"]["recommended_tests"][0]["link"]


def test_regression_active_none_matches_previous_next_step_and_overview(monkeypatch):
    _setup_fake(monkeypatch, {"active": "none", "consent_version": "v1"}, consented=True)
    sample = inputs(attempts=bands_attempts(l=6.5, r=5.5, w=6.5, s=6.5))
    r = next_step_builder.readers
    monkeypatch.setattr(r, "goal_row", lambda _uid: sample.goal)
    monkeypatch.setattr(r, "learner_attempts", lambda _uid: sample.attempts)
    monkeypatch.setattr(r, "published_catalog", lambda: sample.catalog)
    monkeypatch.setattr(r, "lr_answers", lambda _atts: [])
    monkeypatch.setattr(r, "official_criterion_rows", lambda _atts: [])
    monkeypatch.setattr(r, "writing_task_rows", lambda _rows: [])
    monkeypatch.setattr(r, "mock_pool", lambda _uid: [])
    monkeypatch.setattr(r, "difficulties", lambda _qids: {})

    with patch.object(next_step_builder, "datetime") as mock_dt:
        mock_dt.now.return_value = NOW
        actual_ns = next_step_builder.compute_next_step(L1)
    assert actual_ns.pop("impression_id") is not None
    assert actual_ns == build_next_step(sample)

    # Overview aggregator giữ nguyên roadmap khi active='none'
    fake_rm = {"study_milestones": [], "skill_diagnostics": {}, "predicted_overall": 6.0, "roadmap": {"priority_skill": "reading", "weakest_area": "A", "evidence_summary": "B", "weekly_pacing": {"days_remaining": 30}, "recommended_tests": [{"id": "t1", "action_type": "link", "link": "/t1"}]}}
    monkeypatch.setattr(overview_aggregator, "get_user_attempts", lambda _u: [])
    monkeypatch.setattr(overview_aggregator, "get_learner_goal", lambda _u: {"target_overall": 7.0, "test_date": ""})
    monkeypatch.setattr(overview_aggregator, "load_attempt_quality_map", lambda _u, _a: {})
    monkeypatch.setattr(
        overview_aggregator,
        "compute_current_bands",
        lambda _u, _a: {
            "current_bands": {"overall": None, **{k: {"band": None, "source": "none"} for k in ("listening", "reading", "writing", "speaking")}},
            "exam": {"test_date": None, "days_left": None, "date_passed": False},
            "goal_set": False,
        },
    )
    monkeypatch.setattr(overview_aggregator, "resolve_effective_baseline", lambda _u, g, *_a: g)
    monkeypatch.setattr(overview_aggregator, "compute_personalized_roadmap", lambda *_a, **_k: fake_rm)
    monkeypatch.setattr(overview_aggregator, "compute_monthly_progression", lambda *_a, **_k: {"monthly_progression": [], "monthly_scorecard": {}})
    monkeypatch.setattr(overview_aggregator, "get_gamification_state", lambda _u: {})
    monkeypatch.setattr(overview_aggregator, "compute_adaptive_streak", lambda *_a, **_k: {})
    monkeypatch.setattr(overview_aggregator, "compute_learner_badges", lambda *_a, **_k: {})
    monkeypatch.setattr(overview_aggregator, "sync_new_badge_notifications", lambda *_a, **_k: None)
    lp_common.invalidate_user_profile_cache(L1)
    ov = overview_aggregator.compute_learning_profile_overview(L1)
    flush_pending_writes()
    assert ov["roadmap"]["recommended_tests"][0]["link"].startswith("/t1?rec=")
