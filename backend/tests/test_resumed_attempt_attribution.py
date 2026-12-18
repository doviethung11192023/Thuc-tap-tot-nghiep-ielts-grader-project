"""Kiểm thử gắn nguồn gợi ý (rec_impression_id, rec_rank, rec_attributed_at) cho bài làm tiếp và bài mới."""
import logging
import uuid

# Import learning_profile trước để tránh vòng lặp import sẵn có khi chạy riêng file test này.
import app.services.learning_profile  # noqa: F401
from app.services.practice import practice_attempt_lifecycle
from app.services.recommendation_tracking import (
    attach_rec_to_open_attempt,
    clear_tracking_settings_cache,
    flush_pending_writes,
    tracking_settings,
)
from tests.fake_supabase import FakeSupabase

LEARNER_ID = "11111111-1111-4111-8111-111111111111"
OTHER_LEARNER = "22222222-2222-4222-8222-222222222222"
TEST_META = {"id": "test-a", "skill": "reading", "status": "published", "allowed_mode": "both"}


def _setup_db(monkeypatch, logging_enabled: bool, impressions=None, attempts=None) -> FakeSupabase:
    clear_tracking_settings_cache()
    fake = FakeSupabase(
        system_settings=[{"key": "recommendation_tracking", "value": {"logging_enabled": logging_enabled}}],
        learner_profiles=[{"user_id": LEARNER_ID}],
        recommendation_impressions=list(impressions or []),
        attempts=list(attempts or []),
    )
    for mod in (tracking_settings, practice_attempt_lifecycle):
        monkeypatch.setattr(mod, "db", lambda: fake)
    monkeypatch.setattr("app.services.recommendation_tracking.attempt_attribution.db", lambda: fake)
    return fake


def test_open_practice_without_source_attaches_three_columns_and_preserves_started_at(monkeypatch):
    rec_id = str(uuid.uuid4())
    orig_started = "2026-12-10T08:00:00+00:00"
    fake = _setup_db(
        monkeypatch,
        logging_enabled=True,
        impressions=[{"id": rec_id, "learner_id": LEARNER_ID, "items": [{"rank": 2, "test_id": "test-a"}]}],
        attempts=[{
            "id": "att-open-1", "learner_id": LEARNER_ID, "test_id": "test-a",
            "skill": "reading", "mode": "practice", "status": "in_progress",
            "started_at": orig_started, "deadline_at": None,
        }],
    )
    res = practice_attempt_lifecycle.start_attempt(LEARNER_ID, TEST_META, "practice", rec=rec_id, rank=2)
    att = fake.tables["attempts"][0]
    assert res["attempt_id"] == "att-open-1"
    assert res["started_at"] == orig_started
    assert att["started_at"] == orig_started
    assert att["rec_impression_id"] == rec_id
    assert att["rec_rank"] == 2
    assert att["rec_attributed_at"] is not None
    assert att["rec_attributed_at"] != orig_started
    flush_pending_writes()


def test_open_practice_already_attributed_keeps_first_source_and_db_null_guard(monkeypatch):
    rec_first, rec_second = str(uuid.uuid4()), str(uuid.uuid4())
    first_ts = "2026-12-18T10:00:00+00:00"
    fake = _setup_db(
        monkeypatch,
        logging_enabled=True,
        impressions=[
            {"id": rec_first, "learner_id": LEARNER_ID, "items": [{"rank": 1, "test_id": "test-a"}]},
            {"id": rec_second, "learner_id": LEARNER_ID, "items": [{"rank": 3, "test_id": "test-a"}]},
        ],
        attempts=[{
            "id": "att-open-2", "learner_id": LEARNER_ID, "test_id": "test-a",
            "skill": "reading", "mode": "practice", "status": "in_progress",
            "started_at": "2026-12-10T08:00:00+00:00", "deadline_at": None,
            "rec_impression_id": rec_first, "rec_rank": 1, "rec_attributed_at": first_ts,
        }],
    )
    practice_attempt_lifecycle.start_attempt(LEARNER_ID, TEST_META, "practice", rec=rec_second, rank=3)
    att = fake.tables["attempts"][0]
    assert (att["rec_impression_id"], att["rec_rank"], att["rec_attributed_at"]) == (rec_first, 1, first_ts)

    # Kể cả khi bản sao attempt trong bộ nhớ bị cũ (rec_impression_id=None), điều kiện IS NULL ở DB vẫn chặn ghi đè.
    stale_snapshot = {**att, "rec_impression_id": None, "rec_rank": None, "rec_attributed_at": None}
    assert attach_rec_to_open_attempt(LEARNER_ID, stale_snapshot, rec_second, 3) is False
    assert (att["rec_impression_id"], att["rec_rank"], att["rec_attributed_at"]) == (rec_first, 1, first_ts)


def test_open_practice_invalid_rec_is_ignored_and_still_resumes(monkeypatch):
    rec_other = str(uuid.uuid4())
    rec_wrong_test = str(uuid.uuid4())
    rec_valid = str(uuid.uuid4())
    fake = _setup_db(
        monkeypatch,
        logging_enabled=True,
        impressions=[
            {"id": rec_other, "learner_id": OTHER_LEARNER, "items": [{"rank": 1, "test_id": "test-a"}]},
            {"id": rec_wrong_test, "learner_id": LEARNER_ID, "items": [{"rank": 1, "test_id": "test-b"}]},
            {"id": rec_valid, "learner_id": LEARNER_ID, "items": [{"rank": 1, "test_id": "test-a"}]},
        ],
    )
    for bad_rec, bad_rank in [
        (rec_other, 1),
        (rec_wrong_test, 1),
        (rec_valid, 0),
        ("khong-phai-uuid", 1),
        (str(uuid.uuid4()), 1),
    ]:
        fake.tables["attempts"] = [{
            "id": "att-open-3", "learner_id": LEARNER_ID, "test_id": "test-a",
            "skill": "reading", "mode": "practice", "status": "in_progress",
            "started_at": "2026-12-10T08:00:00+00:00", "deadline_at": None,
        }]
        res = practice_attempt_lifecycle.start_attempt(LEARNER_ID, TEST_META, "practice", rec=bad_rec, rank=bad_rank)
        att = fake.tables["attempts"][0]
        assert res["attempt_id"] == "att-open-3"
        assert "rec_impression_id" not in att and "rec_rank" not in att and "rec_attributed_at" not in att


def test_open_practice_update_exception_is_fail_open_with_warning(monkeypatch, caplog):
    rec_id = str(uuid.uuid4())
    fake = _setup_db(
        monkeypatch,
        logging_enabled=True,
        impressions=[{"id": rec_id, "learner_id": LEARNER_ID, "items": [{"rank": 1, "test_id": "test-a"}]}],
        attempts=[{
            "id": "att-open-4", "learner_id": LEARNER_ID, "test_id": "test-a",
            "skill": "reading", "mode": "practice", "status": "in_progress",
            "started_at": "2026-12-10T08:00:00+00:00", "deadline_at": None,
        }],
    )

    class _ReadOkUpdateFailDb:
        def table(self, name):
            q = fake.table(name)
            if name == "attempts":
                def _boom(_payload):
                    raise RuntimeError("DB update lỗi mô phỏng")
                q.update = _boom
            return q

    monkeypatch.setattr("app.services.recommendation_tracking.attempt_attribution.db", lambda: _ReadOkUpdateFailDb())
    with caplog.at_level(logging.WARNING):
        res = practice_attempt_lifecycle.start_attempt(LEARNER_ID, TEST_META, "practice", rec=rec_id, rank=1)
    assert res["attempt_id"] == "att-open-4"
    assert any("Lỗi gắn nguồn gợi ý" in r.message for r in caplog.records)


def test_open_mock_attempt_does_not_attach_rec(monkeypatch):
    rec_id = str(uuid.uuid4())
    fake = _setup_db(
        monkeypatch,
        logging_enabled=True,
        impressions=[{"id": rec_id, "learner_id": LEARNER_ID, "items": [{"rank": 1, "test_id": "test-a"}]}],
        attempts=[{
            "id": "att-mock-1", "learner_id": LEARNER_ID, "test_id": "test-a",
            "skill": "reading", "mode": "mock", "status": "in_progress",
            "started_at": "2026-12-10T08:00:00+00:00", "deadline_at": "2026-12-10T09:00:00+00:00",
        }],
    )
    res = practice_attempt_lifecycle.start_attempt(LEARNER_ID, TEST_META, "mock", rec=rec_id, rank=1)
    att = fake.tables["attempts"][0]
    assert res["attempt_id"] == "att-mock-1"
    assert "rec_impression_id" not in att and "rec_rank" not in att and "rec_attributed_at" not in att


def test_new_practice_with_valid_rec_sets_rec_attributed_at_equal_started_at(monkeypatch):
    rec_id = str(uuid.uuid4())
    fake = _setup_db(
        monkeypatch,
        logging_enabled=True,
        impressions=[{"id": rec_id, "learner_id": LEARNER_ID, "items": [{"rank": 2, "test_id": "test-a"}]}],
    )
    res = practice_attempt_lifecycle.start_attempt(LEARNER_ID, TEST_META, "practice", rec=rec_id, rank=2)
    att = next(a for a in fake.tables["attempts"] if a["id"] == res["attempt_id"])
    assert att["rec_impression_id"] == rec_id
    assert att["rec_rank"] == 2
    assert att["rec_attributed_at"] == att["started_at"]


def test_logging_off_writes_no_rec_columns_on_new_or_resume(monkeypatch):
    fake = _setup_db(monkeypatch, logging_enabled=False)
    fake_rec = str(uuid.uuid4())

    res_new = practice_attempt_lifecycle.start_attempt(LEARNER_ID, TEST_META, "practice", rec=fake_rec, rank=1)
    att_new = next(a for a in fake.tables["attempts"] if a["id"] == res_new["attempt_id"])
    assert "rec_impression_id" not in att_new and "rec_rank" not in att_new and "rec_attributed_at" not in att_new

    res_resume = practice_attempt_lifecycle.start_attempt(LEARNER_ID, TEST_META, "practice", rec=fake_rec, rank=1)
    assert res_resume["attempt_id"] == res_new["attempt_id"]
    assert "rec_impression_id" not in att_new and "rec_rank" not in att_new and "rec_attributed_at" not in att_new
