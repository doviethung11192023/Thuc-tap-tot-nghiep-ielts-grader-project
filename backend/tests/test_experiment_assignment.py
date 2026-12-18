"""Kiểm thử gán nhánh thực nghiệm (A/A, MRT, RCT), cửa sổ thời gian và fail-safe DB."""
import pytest

# Import learning_profile trước để tránh vòng lặp import sẵn có khi chạy riêng file test.
import app.services.learning_profile  # noqa: F401
from app.services.learner_journey import next_step_builder
from app.services.recommendation_tracking import (
    assign_mrt_arm,
    clear_experiment_settings_cache,
    clear_tracking_settings_cache,
    experiment_assigner,
    experiment_settings,
    flush_pending_writes,
    research_consent_service,
    tracking_settings,
)
from tests.fake_supabase import FakeSupabase
from tests.learner_journey_fixtures import NOW, bands_attempts, inputs

L1 = "11111111-1111-4111-8111-111111111111"


@pytest.fixture(autouse=True)
def _clean_caches():
    clear_tracking_settings_cache()
    clear_experiment_settings_cache()
    yield
    flush_pending_writes()
    clear_tracking_settings_cache()
    clear_experiment_settings_cache()


def _setup_fake(monkeypatch, exp_cfg: dict, logging_enabled: bool = True, extra_tables: dict | None = None) -> FakeSupabase:
    tables = {
        "system_settings": [
            {"key": "recommendation_tracking", "value": {"logging_enabled": logging_enabled}},
            {"key": "experiment_config", "value": exp_cfg},
        ],
        "research_consents": [],
        "experiment_assignments": [],
        "recommendation_impressions": [],
        "learner_profiles": [{"user_id": L1}],
    }
    if extra_tables:
        tables.update(extra_tables)
    fake = FakeSupabase(**tables)
    for mod in (
        tracking_settings,
        experiment_settings,
        research_consent_service,
        experiment_assigner,
    ):
        monkeypatch.setattr(mod, "db", lambda: fake)
    monkeypatch.setattr("app.services.recommendation_tracking.impression_logger.db", lambda: fake)
    return fake


def _patch_readers(monkeypatch, sample):
    r = next_step_builder.readers
    monkeypatch.setattr(r, "goal_row", lambda _uid: sample.goal)
    monkeypatch.setattr(r, "learner_attempts", lambda _uid: sample.attempts)
    monkeypatch.setattr(r, "published_catalog", lambda: sample.catalog)
    monkeypatch.setattr(r, "lr_answers", lambda _atts: [])
    monkeypatch.setattr(r, "official_criterion_rows", lambda _atts: [])
    monkeypatch.setattr(r, "writing_task_rows", lambda _rows: [])
    monkeypatch.setattr(r, "mock_pool", lambda _uid: [])
    monkeypatch.setattr(r, "difficulties", lambda _qids: {})


def test_mrt_hash_distribution_and_determinism():
    arms = [assign_mrt_arm("mrt_v1", f"learner-{i // 10}", f"2026-12-{(i % 10) + 10:02d}", 0.5) for i in range(10000)]
    rate = sum(1 for a in arms if a == "treatment") / len(arms)
    assert 0.48 <= rate <= 0.52
    assert assign_mrt_arm("mrt_v1", L1, "2026-12-20", 0.5) == assign_mrt_arm("mrt_v1", L1, "2026-12-20", 0.5)


def test_rct_arm_sticks_on_repeat_and_stops_when_withdrawn(monkeypatch):
    cfg = {"active": "rct", "rct_key": "rct_v1", "p_treatment": 0.5, "consent_version": "v1"}
    fake = _setup_fake(
        monkeypatch,
        cfg,
        extra_tables={
            "research_consents": [
                {"learner_id": L1, "consent_version": "v1", "consented_at": "2026-12-19T00:00:00+00:00", "withdrawn_at": None},
            ],
        },
    )
    sample = inputs(attempts=bands_attempts(l=6.5, r=5.5, w=6.5, s=6.5))
    _patch_readers(monkeypatch, sample)

    res1 = next_step_builder.compute_next_step(L1)
    flush_pending_writes()
    first_arm = fake.tables["experiment_assignments"][0]["arm"]

    # Đổi p_treatment vẫn phải giữ nguyên nhánh đã lưu trong experiment_assignments
    fake.tables["system_settings"][1]["value"] = {**cfg, "p_treatment": 0.0 if first_arm == "treatment" else 1.0}
    clear_experiment_settings_cache()
    res2 = next_step_builder.compute_next_step(L1)
    flush_pending_writes()
    assert len(fake.tables["experiment_assignments"]) == 1
    assert res2["suggestions"] == res1["suggestions"]

    # Rút lui -> trả về treatment thật của Engine A và không gán experiment_key
    research_consent_service.update_consent(L1, "withdraw", "v1")
    res3 = next_step_builder.compute_next_step(L1)
    flush_pending_writes()
    latest_imp = fake.tables["recommendation_impressions"][-1]
    assert latest_imp["arm"] is None and latest_imp["experiment_key"] is None
    assert res3["priority_skill"] == "reading"


def test_experiment_gates_time_window_logging_flag_and_db_error(monkeypatch):
    cfg = {
        "active": "mrt", "mrt_key": "mrt_v1", "p_treatment": 0.5, "consent_version": "v1",
        "starts_at": "2026-12-20T00:00:00+00:00", "ends_at": "2026-12-25T00:00:00+00:00",
    }
    _setup_fake(monkeypatch, cfg, logging_enabled=True)
    assert experiment_settings.get_effective_experiment(NOW)["effective_active"] == "none"

    clear_tracking_settings_cache()
    _setup_fake(monkeypatch, {"active": "mrt", "mrt_key": "mrt_v1"}, logging_enabled=False)
    assert experiment_settings.get_effective_experiment(NOW)["effective_active"] == "none"

    clear_experiment_settings_cache()
    calls = {"n": 0}

    class _ErrDb:
        def table(self, _name):
            calls["n"] += 1
            raise RuntimeError("DB failure")

    monkeypatch.setattr(experiment_settings, "db", lambda: _ErrDb())
    assert experiment_settings.get_experiment_config()["active"] == "none"
    assert experiment_settings.get_experiment_config()["active"] == "none"
    assert calls["n"] == 1


def test_aa_mode_keeps_real_engine_a_and_logs_arm(monkeypatch):
    cfg = {"active": "aa", "aa_key": "aa_v1", "p_treatment": 0.5, "consent_version": "v1"}
    fake = _setup_fake(
        monkeypatch,
        cfg,
        extra_tables={
            "research_consents": [
                {"learner_id": L1, "consent_version": "v1", "consented_at": "2026-12-19T00:00:00+00:00", "withdrawn_at": None},
            ],
        },
    )
    sample = inputs(attempts=bands_attempts(l=6.5, r=5.5, w=6.5, s=6.5))
    _patch_readers(monkeypatch, sample)
    res = next_step_builder.compute_next_step(L1)
    flush_pending_writes()

    assert res["suggestions"] and len(fake.tables["recommendation_impressions"]) == 1
    imp = fake.tables["recommendation_impressions"][0]
    assert imp["experiment_key"] == "aa_v1"
    assert imp["arm"] in ("treatment", "control")
