"""Kiểm thử ghi nhận impression gợi ý (Engine A/B) và attribution lượt làm bài Tầng 3."""
import logging
import uuid
from unittest.mock import patch

import pytest

# Import package learning_profile trước để tránh lỗi vòng lặp import sẵn có khi chạy riêng file test này
# (next_step_builder -> journey_data_readers -> valid_study_day -> learning_profile/__init__ -> next_step_builder).
import app.services.learning_profile  # noqa: F401
from app.services.learner_journey import next_step_builder
from app.services.learner_journey.next_step_rules import build_next_step
from app.services.practice import practice_attempt_lifecycle
from app.services.recommendation_tracking import (
    attach_roadmap_links, clear_tracking_settings_cache, flush_pending_writes,
    list_hash, log_impression, tracking_settings,
)
from tests.fake_supabase import FakeSupabase
from tests.learner_journey_fixtures import NOW, bands_attempts, inputs

LEARNER_ID = "11111111-1111-4111-8111-111111111111"
OTHER_LEARNER = "22222222-2222-4222-8222-222222222222"


@pytest.fixture(autouse=True)
def _reset_flag_cache():
    clear_tracking_settings_cache()
    yield
    flush_pending_writes()
    clear_tracking_settings_cache()


def _install_fake_db(monkeypatch, logging_enabled: bool, extra_tables: dict | None = None) -> FakeSupabase:
    tables = {
        "system_settings": [{"key": "recommendation_tracking", "value": {"logging_enabled": logging_enabled}}],
        "recommendation_impressions": [], "learner_profiles": [{"user_id": LEARNER_ID}], "attempts": [],
    }
    if extra_tables:
        tables.update(extra_tables)
    fake = FakeSupabase(**tables)
    for mod in (tracking_settings, practice_attempt_lifecycle):
        monkeypatch.setattr(mod, "db", lambda: fake)
    monkeypatch.setattr("app.services.recommendation_tracking.impression_logger.db", lambda: fake)
    monkeypatch.setattr("app.services.recommendation_tracking.attempt_attribution.db", lambda: fake)
    return fake


def _patch_journey_readers(monkeypatch, goal, attempts, catalog):
    readers = next_step_builder.readers
    for k, fn in (("goal_row", lambda _u: goal), ("learner_attempts", lambda _u: attempts),
                  ("published_catalog", lambda: catalog), ("lr_answers", lambda _a: []),
                  ("official_criterion_rows", lambda _a: []), ("writing_task_rows", lambda _r: []),
                  ("mock_pool", lambda _u: []), ("difficulties", lambda _q: {})):
        monkeypatch.setattr(readers, k, fn)


def test_flag_off_keeps_next_step_payload_identical_and_skips_db(monkeypatch):
    fake = _install_fake_db(monkeypatch, logging_enabled=False)
    sample = inputs(attempts=bands_attempts(l=6.5, r=5.5, w=6.5, s=6.5))
    _patch_journey_readers(monkeypatch, sample.goal, sample.attempts, sample.catalog)

    with patch.object(next_step_builder, "datetime") as mock_dt:
        mock_dt.now.return_value = NOW
        actual = next_step_builder.compute_next_step(LEARNER_ID)
    expected = build_next_step(sample)

    flush_pending_writes()
    assert fake.tables["recommendation_impressions"] == []
    assert actual.pop("impression_id") is None
    assert actual == expected


def test_flag_on_logs_once_per_day_and_is_idempotent(monkeypatch):
    fake = _install_fake_db(monkeypatch, logging_enabled=True)
    sample = inputs(attempts=bands_attempts(l=6.5, r=5.5, w=6.5, s=6.5))
    _patch_journey_readers(monkeypatch, sample.goal, sample.attempts, sample.catalog)

    first = next_step_builder.compute_next_step(LEARNER_ID)
    flush_pending_writes()
    second = next_step_builder.compute_next_step(LEARNER_ID)
    flush_pending_writes()

    assert first["impression_id"] is not None
    assert uuid.UUID(first["impression_id"]).version == 5
    assert second["impression_id"] == first["impression_id"]
    rows = fake.tables["recommendation_impressions"]
    assert len(rows) == 1
    assert rows[0]["engine"] == "next_step"
    assert rows[0]["algorithm_version"] == "next_step@4a21ea5"


def test_insert_failure_is_fail_open_and_logs_warning(monkeypatch, caplog):
    _install_fake_db(monkeypatch, logging_enabled=True)
    sample = inputs(attempts=bands_attempts(l=6.5, r=5.5, w=6.5, s=6.5))
    _patch_journey_readers(monkeypatch, sample.goal, sample.attempts, sample.catalog)

    class _BrokenDb:
        def table(self, _name):
            raise RuntimeError("DB timeout mô phỏng")

    monkeypatch.setattr("app.services.recommendation_tracking.impression_logger.db", lambda: _BrokenDb())

    with caplog.at_level(logging.WARNING):
        res = next_step_builder.compute_next_step(LEARNER_ID)
        flush_pending_writes()

    assert res["goal_set"] is True and res["suggestions"]
    assert res["impression_id"] is not None
    assert any("Không ghi được recommendation_impression" in r.message for r in caplog.records)


def test_list_hash_invariant_to_key_order_and_sensitive_to_test_id():
    items_a = [{"rank": 1, "test_id": "T1", "parts": [1], "kind": "part"}]
    items_b = [{"kind": "part", "parts": [1], "test_id": "T1", "rank": 1}]
    items_c = [{"rank": 1, "test_id": "T2", "parts": [1], "kind": "part"}]

    assert list_hash("next_step", items_a) == list_hash("next_step", items_b)
    assert list_hash("next_step", items_a) != list_hash("next_step", items_c)


def test_attempt_attribution_valid_invalid_and_resume(monkeypatch):
    rec_ok = str(uuid.uuid4())
    rec_other = str(uuid.uuid4())
    fake = _install_fake_db(
        monkeypatch,
        logging_enabled=True,
        extra_tables={
            "recommendation_impressions": [
                {"id": rec_ok, "learner_id": LEARNER_ID, "items": [{"rank": 1, "test_id": "test-a"}]},
                {"id": rec_other, "learner_id": OTHER_LEARNER, "items": [{"rank": 1, "test_id": "test-a"}]},
            ],
        },
    )
    test_meta = {"id": "test-a", "skill": "reading", "status": "published", "allowed_mode": "practice"}

    # Hợp lệ -> lưu rec_impression_id + rec_rank + rec_attributed_at
    res_ok = practice_attempt_lifecycle.start_attempt(LEARNER_ID, test_meta, "practice", rec=rec_ok, rank=2)
    att_ok = next(a for a in fake.tables["attempts"] if a["id"] == res_ok["attempt_id"])
    assert att_ok["rec_impression_id"] == rec_ok and att_ok["rec_rank"] == 2 and att_ok["rec_attributed_at"] == att_ok["started_at"]

    # Làm tiếp bài dở -> không ghi đè rec_rank thành 5
    practice_attempt_lifecycle.start_attempt(LEARNER_ID, test_meta, "practice", rec=rec_ok, rank=5)
    assert att_ok["rec_rank"] == 2

    # Các ca không hợp lệ -> fail-open (vẫn tạo attempt, không gắn cột rec)
    for bad_rec, bad_rank in [(rec_other, 1), (rec_ok, 0), ("khong-phai-uuid", 1), (str(uuid.uuid4()), 1)]:
        fake.tables["attempts"].clear()
        practice_attempt_lifecycle.start_attempt(LEARNER_ID, test_meta, "practice", rec=bad_rec, rank=bad_rank)
        assert "rec_impression_id" not in fake.tables["attempts"][0]
        assert "rec_rank" not in fake.tables["attempts"][0]

    fake.tables["attempts"].clear()
    other_t = {"id": "test-khac", "skill": "reading", "status": "published", "allowed_mode": "practice"}
    practice_attempt_lifecycle.start_attempt(LEARNER_ID, other_t, "practice", rec=rec_ok, rank=1)
    assert "rec_impression_id" not in fake.tables["attempts"][0]


def test_roadmap_links_appended_only_when_flag_enabled(monkeypatch):
    def _sample_bundle():
        return {
            "skill_diagnostics": {"reading": {"current_band": 5.5, "gap": 1.5, "attempts_count": 3}},
            "roadmap": {
                "priority_skill": "reading", "weakest_area": "Matching", "evidence_summary": "50%",
                "weekly_pacing": {"days_remaining": 30},
                "recommended_tests": [
                    {"id": "r1", "action_type": "link", "link": "/test-practice/reading/r1?mode=practice"},
                    {"id": "random-mock-reading", "action_type": "random_mock", "link": ""},
                    {"id": "r2", "action_type": "link", "link": "/test-practice/reading/r2?mode=exam"},
                ],
            },
        }
    _install_fake_db(monkeypatch, logging_enabled=False)
    off_b = _sample_bundle()
    attach_roadmap_links(off_b, log_impression(LEARNER_ID, "roadmap", off_b))
    assert off_b["roadmap"]["recommended_tests"][0]["link"] == "/test-practice/reading/r1?mode=practice"
    clear_tracking_settings_cache()
    _install_fake_db(monkeypatch, logging_enabled=True)
    on_b = _sample_bundle()
    imp_id = log_impression(LEARNER_ID, "roadmap", on_b)
    flush_pending_writes()
    attach_roadmap_links(on_b, imp_id)
    recs = on_b["roadmap"]["recommended_tests"]
    assert recs[0]["link"] == f"/test-practice/reading/r1?mode=practice&rec={imp_id}&rank=1"
    assert recs[1]["link"] == ""
    assert recs[2]["link"] == f"/test-practice/reading/r2?mode=exam&rec={imp_id}&rank=3"


def test_tracking_settings_error_caches_fail_open_30s(monkeypatch):
    calls = {"n": 0}
    class _ErrDb:
        def table(self, _n):
            calls["n"] += 1
            raise RuntimeError("DB down")
    monkeypatch.setattr(tracking_settings, "db", lambda: _ErrDb())
    assert tracking_settings.get_tracking_settings() == {"logging_enabled": False}
    assert tracking_settings.get_tracking_settings() == {"logging_enabled": False}
    assert calls["n"] == 1
