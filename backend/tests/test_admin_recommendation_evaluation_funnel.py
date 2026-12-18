"""Kiểm thử tính phễu Tầng 3 dashboard Admin bằng tay trên ≥ 3 learner và loại trừ tài khoản nội bộ."""
from datetime import datetime, timedelta, timezone
import json

import pytest

# Import learning_profile trước để tránh vòng lặp import sẵn có khi chạy riêng file test.
import app.services.learning_profile  # noqa: F401
from app.services.recommendation_evaluation import dashboard_service, evaluation_data_readers
from app.services.recommendation_tracking import tracking_settings
from tests.fake_supabase import FakeSupabase

L1 = "11111111-1111-4111-8111-111111111111"
L2 = "22222222-2222-4222-8222-222222222222"
L3 = "33333333-3333-4333-8333-333333333333"
L_EXCLUDED = "99999999-9999-4999-8999-999999999999"


def test_funnel_hand_calculated_with_resumed_late_and_excluded_learners(monkeypatch):
    tracking_settings.clear_tracking_settings_cache()
    now = datetime.now(timezone.utc)
    ts1 = (now - timedelta(days=5)).replace(hour=4, minute=0, second=0, microsecond=0)
    ts2 = ts1 + timedelta(days=1)
    ts3 = ts1 + timedelta(days=2)

    fake_db = FakeSupabase(
        system_settings=[
            {"key": "recommendation_tracking", "value": {"logging_enabled": True}},
            {"key": "evaluation_excluded_learners", "value": [L_EXCLUDED]},
        ],
        recommendation_impressions=[
            {"id": "imp-1", "learner_id": L1, "engine": "next_step", "items": [{"test_id": "t1"}], "created_at": ts1.isoformat()},
            {"id": "imp-2", "learner_id": L2, "engine": "next_step", "items": [{"test_id": "t2"}], "created_at": ts2.isoformat()},
            {"id": "imp-3", "learner_id": L3, "engine": "roadmap", "items": [{"test_id": "t3"}], "created_at": ts3.isoformat()},
            {"id": "imp-excl", "learner_id": L_EXCLUDED, "engine": "next_step", "items": [{"test_id": "t1"}], "created_at": ts1.isoformat()},
        ],
        attempts=[
            # L1: bài mới bắt đầu sau 2h, đã chấm -> start=1, valid_comp=1, follow=1, retention=1
            {
                "id": "a1", "learner_id": L1, "test_id": "t1", "skill": "reading", "status": "scored",
                "rec_impression_id": "imp-1", "rec_rank": 1,
                "started_at": (ts1 + timedelta(hours=2)).isoformat(),
                "submitted_at": (ts1 + timedelta(hours=3)).isoformat(),
            },
            # L2: bắt đầu sau 30h (>24h), nộp trong 7d nhưng chưa chấm -> start=0, valid_comp=0, follow=1, ret=1
            {
                "id": "a2", "learner_id": L2, "test_id": "t2", "skill": "reading", "status": "in_progress",
                "rec_impression_id": "imp-2", "rec_rank": 2,
                "started_at": (ts2 + timedelta(hours=30)).isoformat(),
                "submitted_at": None,
            },
            # L3: bài làm tiếp (started trước ts3, nhưng được nộp trong ts3 + 4h) -> start=1, comp=1, follow=1, ret=1
            {
                "id": "a3", "learner_id": L3, "test_id": "t3", "skill": "listening", "status": "scored",
                "rec_impression_id": "imp-3", "rec_rank": 3,
                "started_at": (ts3 - timedelta(days=2)).isoformat(),
                "submitted_at": (ts3 + timedelta(hours=4)).isoformat(),
            },
            # Tài khoản bị loại trừ không được ảnh hưởng tới tổng hợp
            {
                "id": "a-excl", "learner_id": L_EXCLUDED, "test_id": "t1", "skill": "reading", "status": "scored",
                "rec_impression_id": "imp-excl", "rec_rank": 1,
                "started_at": (ts1 + timedelta(hours=1)).isoformat(),
                "submitted_at": (ts1 + timedelta(hours=2)).isoformat(),
            },
        ],
    )
    monkeypatch.setattr(evaluation_data_readers, "db", lambda: fake_db)
    monkeypatch.setattr(tracking_settings, "db", lambda: fake_db)

    res = dashboard_service.get_funnel(days=30, engine="all")
    ov = res["overall"]
    assert res["excluded_count"] == 1
    assert ov["impressions"] == 3
    assert ov["learners"] == 3
    assert ov["start_and_keep_24h"] == {"count": 2, "total": 3, "rate": pytest.approx(2 / 3, abs=1e-4)}
    assert ov["valid_completion"] == {"count": 2, "total": 3, "rate": pytest.approx(2 / 3, abs=1e-4)}
    assert ov["follow_7d"] == {"count": 3, "total": 3, "rate": 1.0}
    assert ov["retention_7d"] == {"count": 3, "total": 3, "rate": 1.0}
    assert ov["rank_distribution"] == {"1": 1, "2": 1, "3": 1, "other": 0}
    assert len(ov["daily_series"]) == 3
    assert res["by_engine"]["next_step"]["impressions"] == 2
    assert res["by_engine"]["next_step"]["start_and_keep_24h"]["count"] == 1
    assert res["by_engine"]["roadmap"]["impressions"] == 1
    assert res["by_engine"]["roadmap"]["start_and_keep_24h"]["count"] == 1
    dumped = json.dumps(res, ensure_ascii=False)
    for lid in (L1, L2, L3, L_EXCLUDED):
        assert lid not in dumped


def test_funnel_empty_and_follow_old_unlinked_resumed(monkeypatch):
    tracking_settings.clear_tracking_settings_cache()
    now = datetime.now(timezone.utc)
    ts = now - timedelta(days=3)
    fake_db = FakeSupabase(
        system_settings=[{"key": "recommendation_tracking", "value": {"logging_enabled": False}}],
        recommendation_impressions=[
            {"id": "imp-1", "learner_id": L1, "engine": "next_step", "items": [{"test_id": "t1"}], "created_at": ts.isoformat()},
            {"id": "imp-2", "learner_id": L2, "engine": "next_step", "items": [{"test_id": "t2"}], "created_at": ts.isoformat()},
        ],
        attempts=[
            # L1 nộp lại bài dở cũ không qua link trong 7d -> tính follow_7d và retention_7d
            {
                "id": "a1", "learner_id": L1, "test_id": "t1", "skill": "reading", "status": "scored",
                "rec_impression_id": None, "rec_rank": None,
                "started_at": (ts - timedelta(days=1)).isoformat(),
                "submitted_at": (ts + timedelta(days=1)).isoformat(),
            },
        ],
    )
    monkeypatch.setattr(evaluation_data_readers, "db", lambda: fake_db)
    monkeypatch.setattr(tracking_settings, "db", lambda: fake_db)

    res = dashboard_service.get_funnel(days=30, engine="all")
    assert res["overall"]["start_and_keep_24h"]["count"] == 0
    assert res["overall"]["follow_7d"] == {"count": 1, "total": 2, "rate": 0.5}
    assert res["overall"]["retention_7d"] == {"count": 1, "total": 2, "rate": 0.5}
    assert "Ghi log đang tắt" in res["data_note"]
