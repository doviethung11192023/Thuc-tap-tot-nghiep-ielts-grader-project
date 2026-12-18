"""Kiểm thử API Admin đánh giá gợi ý (phân quyền 403, days 400, snapshot thiếu, cache, validator + audit)."""
from datetime import datetime, timezone
import json

from fastapi.testclient import TestClient
import pytest

# Import learning_profile trước để tránh vòng lặp import sẵn có khi chạy riêng file test.
import app.services.learning_profile  # noqa: F401
from app.core.security import User, get_current_active_user
from app.main import app
from app.services.admin import staff_accounts, system_settings_service
from app.services.recommendation_evaluation import (
    REC_EVAL_CACHE_KEYS,
    dashboard_service,
    evaluation_data_readers,
    evaluation_snapshot_reader,
)
from app.services.recommendation_tracking import experiment_settings, tracking_settings
from tests.fake_supabase import FakeSupabase

ADMIN_ID = "aaaaaaaa-0000-0000-0000-000000000001"
BASE = "/api/v1/admin/recommendation-evaluation"
SETTINGS = "/api/v1/admin/core/settings"


class _FakeRedis:
    def __init__(self):
        self.store: dict[str, str] = {}
        self.deleted: list[tuple[str, ...]] = []

    async def get(self, key: str):
        return self.store.get(key)

    async def setex(self, key: str, _ttl: int, val: str):
        self.store[key] = val

    async def delete(self, *keys: str):
        self.deleted.append(keys)
        for k in keys:
            self.store.pop(k, None)


@pytest.fixture
def admin_client(monkeypatch):
    tracking_settings.clear_tracking_settings_cache()
    experiment_settings.clear_experiment_settings_cache()
    now_iso = datetime.now(timezone.utc).isoformat()
    fake_db = FakeSupabase(
        system_settings=[
            {"key": "recommendation_tracking", "value": {"logging_enabled": False}},
            {"key": "experiment_config", "value": {"active": "none", "aa_key": "aa_v1", "mrt_key": "mrt_v1", "rct_key": "rct_v1", "p_treatment": 0.5, "consent_version": "v1"}},
        ],
        recommendation_impressions=[{"id": "imp-1", "learner_id": "11111111-1111-4111-8111-111111111111", "engine": "next_step", "items": [], "created_at": now_iso}],
        attempts=[],
        research_consents=[],
        experiment_assignments=[],
        learner_goal_history=[],
        learner_profiles=[],
        audit_logs=[],
    )
    for mod in (evaluation_data_readers, tracking_settings, experiment_settings, system_settings_service, staff_accounts):
        monkeypatch.setattr(mod, "db", lambda: fake_db)
    fake_redis = _FakeRedis()
    prev_redis = getattr(app.state, "redis", None)
    app.state.redis = fake_redis
    app.dependency_overrides[get_current_active_user] = lambda: User(id=ADMIN_ID, role="admin", is_active=True)
    yield TestClient(app), fake_db, fake_redis
    app.dependency_overrides.clear()
    app.state.redis = prev_redis
    tracking_settings.clear_tracking_settings_cache()
    experiment_settings.clear_experiment_settings_cache()


def test_routes_permissions_days_validation_and_missing_snapshot(admin_client, monkeypatch, tmp_path):
    client, _fake_db, fake_redis = admin_client

    for role in ("learner", "expert"):
        app.dependency_overrides[get_current_active_user] = lambda r=role: User(id=ADMIN_ID, role=r, is_active=True)
        assert client.get(f"{BASE}/overview").status_code == 403
        assert client.put(f"{SETTINGS}/recommendation_tracking", json={"value": {"logging_enabled": True}}).status_code == 403

    app.dependency_overrides[get_current_active_user] = lambda: User(id=ADMIN_ID, role="admin", is_active=True)
    assert client.get(f"{BASE}/overview?days=15").status_code == 400
    assert client.get(f"{BASE}/funnel?days=30&engine=other").status_code == 400

    # Snapshot thiếu -> overview vẫn 200 với snapshot: null
    monkeypatch.setattr(dashboard_service, "load_evaluation_snapshot", lambda: evaluation_snapshot_reader.load_evaluation_snapshot(tmp_path / "missing.json"))
    for ep in ("overview", "funnel", "experiments", "personalization"):
        res = client.get(f"{BASE}/{ep}?days=30")
        assert res.status_code == 200
        data = res.json()["data"]
        assert data["data_note"] and "tài khoản nội bộ" in data["data_note"]
        if ep == "overview":
            assert data["snapshot"] is None
    assert "admin:rec-eval:v1:overview:30" in fake_redis.store


def test_settings_validators_audit_and_cache_invalidation(admin_client):
    client, fake_db, fake_redis = admin_client
    client.get(f"{BASE}/overview?days=30")
    assert "admin:rec-eval:v1:overview:30" in fake_redis.store

    # Validator sai -> 400 và không ghi audit
    bad_cases = [
        ("recommendation_tracking", {"logging_enabled": "yes"}),
        ("recommendation_tracking", {"logging_enabled": True, "extra": 1}),
        ("experiment_config", {"active": "bad", "aa_key": "a", "mrt_key": "m", "rct_key": "r", "p_treatment": 0.5, "consent_version": "v1"}),
        ("experiment_config", {"active": "aa", "aa_key": "a", "mrt_key": "m", "rct_key": "r", "p_treatment": 1.0, "consent_version": "v1"}),
        ("experiment_config", {"active": "aa", "aa_key": "a", "mrt_key": "m", "rct_key": "r", "p_treatment": 0.5, "consent_version": "v1", "starts_at": "2026-12-20T00:00:00"}),
        ("experiment_config", {"active": "aa", "aa_key": "a", "mrt_key": "m", "rct_key": "r", "p_treatment": 0.5, "consent_version": "v1", "starts_at": "2026-12-20T00:00:00Z", "ends_at": "2026-12-19T00:00:00Z"}),
        ("experiment_config", {"active": "aa", "aa_key": "", "mrt_key": "m", "rct_key": "r", "p_treatment": 0.5, "consent_version": "v1"}),
        ("evaluation_excluded_learners", ["khong-phai-uuid"]),
        ("evaluation_excluded_learners", ["11111111-1111-4111-8111-111111111111"] * 501),
    ]
    for key, val in bad_cases:
        assert client.put(f"{SETTINGS}/{key}", json={"value": val}).status_code == 400
    assert fake_db.tables["audit_logs"] == []

    # Lưu hợp lệ -> 200, ghi audit, xoá cache dashboard & in-process cache
    r1 = client.put(f"{SETTINGS}/recommendation_tracking", json={"value": {"logging_enabled": True}})
    assert r1.status_code == 200
    assert "admin:rec-eval:v1:overview:30" not in fake_redis.store
    assert any(set(REC_EVAL_CACHE_KEYS) <= set(batch) for batch in fake_redis.deleted)

    r2 = client.put(
        f"{SETTINGS}/experiment_config",
        json={"value": {"active": "aa", "aa_key": "aa_v1", "mrt_key": "mrt_v1", "rct_key": "rct_v1", "p_treatment": 0.5, "consent_version": "v1", "starts_at": "2026-12-20T00:00:00+07:00", "ends_at": "2026-12-27T00:00:00+07:00"}},
    )
    assert r2.status_code == 200
    r3 = client.put(f"{SETTINGS}/evaluation_excluded_learners", json={"value": ["11111111-1111-4111-8111-111111111111"]})
    assert r3.status_code == 200
    assert len(fake_db.tables["audit_logs"]) == 3
    assert json.loads(json.dumps(r3.json()))["data"]["value"] == ["11111111-1111-4111-8111-111111111111"]
