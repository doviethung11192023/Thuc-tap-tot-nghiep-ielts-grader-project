"""Kiểm thử SRM, đếm đồng thuận, cá nhân hoá, lịch sử mục tiêu và chặn rò rỉ PII (learner_id/email)."""
from datetime import datetime, timedelta, timezone
import json

import pytest

# Import learning_profile trước để tránh vòng lặp import sẵn có khi chạy riêng file test.
import app.services.learning_profile  # noqa: F401
from app.services.recommendation_evaluation import dashboard_service, evaluation_data_readers, experiment_aggregator
from app.services.recommendation_tracking import experiment_settings, tracking_settings
from tests.fake_supabase import FakeSupabase

L1 = "11111111-1111-4111-8111-111111111111"
L2 = "22222222-2222-4222-8222-222222222222"


def test_compute_srm_500_vs_600_thresholds():
    ok_srm = experiment_aggregator.compute_srm(500, 500, expected_p=0.5)
    assert ok_srm["alert"] is False
    assert ok_srm["p"] == pytest.approx(1.0)

    bad_srm = experiment_aggregator.compute_srm(600, 400, expected_p=0.5)
    assert bad_srm["alert"] is True
    assert bad_srm["p"] < 0.001
    assert bad_srm["p"] == pytest.approx(2.539628589470864e-10, rel=1e-4)


def test_experiments_and_personalization_aggregation_and_no_pii(monkeypatch):
    tracking_settings.clear_tracking_settings_cache()
    experiment_settings.clear_experiment_settings_cache()
    ts = (datetime.now(timezone.utc) - timedelta(days=2)).isoformat()

    fake_db = FakeSupabase(
        system_settings=[
            {"key": "recommendation_tracking", "value": {"logging_enabled": True}},
            {"key": "experiment_config", "value": {"active": "aa", "aa_key": "aa_v1", "p_treatment": 0.5}},
        ],
        research_consents=[
            {"learner_id": L1, "consent_version": "v1", "consented_at": ts, "withdrawn_at": None},
            {"learner_id": L2, "consent_version": "v1", "consented_at": ts, "withdrawn_at": ts},
        ],
        experiment_assignments=[
            {"learner_id": L1, "experiment_key": "aa_v1", "arm": "treatment", "consent_at": ts, "assigned_at": ts, "withdrawn_at": None},
            {"learner_id": L2, "experiment_key": "aa_v1", "arm": "control", "consent_at": ts, "assigned_at": ts, "withdrawn_at": ts},
        ],
        recommendation_impressions=[
            {
                "id": "i1", "learner_id": L1, "engine": "next_step", "experiment_key": "aa_v1", "arm": "treatment",
                "priority_skill": "reading", "weak_spot": {"key": "matching_headings"},
                "items": [{"test_id": "t1", "predicted_correct": 0.62}, {"test_id": "t2", "predicted_correct": 0.58}],
                "list_hash": "h1", "created_at": ts,
            },
            {
                "id": "i2", "learner_id": L2, "engine": "roadmap", "experiment_key": "aa_v1", "arm": "control",
                "priority_skill": "writing", "weak_spot": {"label": "Task Response"},
                "items": [{"test_id": "t2"}], "list_hash": "h2", "created_at": ts,
            },
        ],
        learner_goal_history=[
            {"learner_id": L1, "target_overall": 7.0, "changed_at": ts},
            {"learner_id": L1, "target_overall": 7.5, "changed_at": ts},
        ],
        learner_profiles=[
            {"user_id": L1, "target_overall": 7.5},
            {"user_id": L2, "target_overall": 6.5},
        ],
    )
    for mod in (evaluation_data_readers, tracking_settings, experiment_settings):
        monkeypatch.setattr(mod, "db", lambda: fake_db)

    exp_res = dashboard_service.get_experiments(days=30)
    assert exp_res["consents"] == {"active": 1, "withdrawn": 1, "total": 2}
    assert len(exp_res["impressions_by_experiment"]) == 1
    row = exp_res["impressions_by_experiment"][0]
    assert row["experiment_key"] == "aa_v1" and row["treatment"] == 1 and row["control"] == 1
    assert row["srm"]["alert"] is False
    assert exp_res["assignments_by_experiment"] == [
        {"experiment_key": "aa_v1", "treatment": 1, "control": 0, "withdrawn": 1, "total": 2}
    ]

    pers_res = dashboard_service.get_personalization(days=30)
    assert pers_res["priority_skill_by_engine"] == {"next_step": {"reading": 1}, "roadmap": {"writing": 1}}
    assert pers_res["top_weak_spots"] == [{"label": "matching_headings", "count": 1}, {"label": "Task Response", "count": 1}]
    assert pers_res["diversity"] == {
        "unique_lists": 2, "unique_learners": 2, "lists_per_learner": 1.0, "unique_tests_recommended": 2,
    }
    assert pers_res["goal_history"] == {
        "changes_count": 2, "learners_changed_count": 1,
        "current_target_distribution": [{"band": "6.5", "count": 1}, {"band": "7.5", "count": 1}],
    }
    assert pers_res["engine_a_avg_predicted_correct"] == pytest.approx(0.6)

    for payload in (exp_res, pers_res):
        raw_txt = json.dumps(payload, ensure_ascii=False)
        assert L1 not in raw_txt and L2 not in raw_txt
        assert "learner_id" not in raw_txt and "email" not in raw_txt
