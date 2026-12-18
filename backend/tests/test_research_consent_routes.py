"""Kiểm thử API GET/POST đồng thuận tham gia nghiên cứu, kiểm tra lỗi version và xoá cache khi rút lui."""
import json
from typing import Any

import pytest
from fastapi.testclient import TestClient

# Import learning_profile trước để tránh vòng lặp import sẵn có khi chạy riêng file test.
import app.services.learning_profile  # noqa: F401
from app.core.learning_profile_redis_cache import _key
from app.core.security import User, get_current_active_user
from app.main import app
from app.services.learning_profile import common as lp_common
from app.services.recommendation_tracking import (
    clear_experiment_settings_cache,
    clear_tracking_settings_cache,
    experiment_assigner,
    experiment_settings,
    research_consent_service,
    tracking_settings,
)
from tests.fake_supabase import FakeSupabase

LEARNER_ID = "11111111-1111-4111-8111-111111111111"


class _FakeRedis:
    def __init__(self):
        self.store: dict[str, str] = {}
        self.deleted: list[tuple[str, ...]] = []

    async def get(self, key: str):
        return self.store.get(key)

    async def setex(self, key: str, _ttl: int, value: str):
        self.store[key] = value

    async def delete(self, *keys: str):
        self.deleted.append(keys)
        for k in keys:
            self.store.pop(k, None)


@pytest.fixture
def consent_client(monkeypatch):
    clear_tracking_settings_cache()
    clear_experiment_settings_cache()
    fake_db = FakeSupabase(
        system_settings=[
            {"key": "recommendation_tracking", "value": {"logging_enabled": True}},
            {"key": "experiment_config", "value": {"active": "rct", "rct_key": "rct_v1", "p_treatment": 0.5, "consent_version": "v1"}},
        ],
        learner_profiles=[{"user_id": LEARNER_ID}],
        research_consents=[],
        experiment_assignments=[],
    )
    for mod in (tracking_settings, experiment_settings, research_consent_service, experiment_assigner):
        monkeypatch.setattr(mod, "db", lambda: fake_db)

    fake_redis = _FakeRedis()
    prev_redis = getattr(app.state, "redis", None)
    app.state.redis = fake_redis
    app.dependency_overrides[get_current_active_user] = lambda: User(id=LEARNER_ID, role="learner", is_active=True)
    client = TestClient(app)
    yield client, fake_db, fake_redis
    app.dependency_overrides.pop(get_current_active_user, None)
    app.state.redis = prev_redis
    clear_tracking_settings_cache()
    clear_experiment_settings_cache()


def _assert_no_arm_leak(payload: dict[str, Any]) -> None:
    text = json.dumps(payload, ensure_ascii=False)
    assert '"arm"' not in text and '"experiment_key"' not in text


def test_consent_get_accept_wrong_version_and_withdraw_clears_cache(consent_client):
    client, fake_db, fake_redis = consent_client

    r0 = client.get("/api/v1/test-practice/learning-profile/research-consent")
    assert r0.status_code == 200
    assert r0.json()["data"] == {"status": "none", "consent_version": "v1", "experiment_active": True}
    _assert_no_arm_leak(r0.json())

    # Sai consent_version -> 400
    bad = client.post(
        "/api/v1/test-practice/learning-profile/research-consent",
        json={"action": "accept", "consent_version": "v99"},
    )
    assert bad.status_code == 400

    # Đồng ý khi RCT đang bật -> lưu đồng thuận + gán RCT trên DB, nhưng không trả arm cho learner
    ok_res = client.post(
        "/api/v1/test-practice/learning-profile/research-consent",
        json={"action": "accept", "consent_version": "v1"},
    )
    assert ok_res.status_code == 200
    assert ok_res.json()["data"]["status"] == "consented"
    _assert_no_arm_leak(ok_res.json())
    assert len(fake_db.tables["experiment_assignments"]) == 1

    # Nạp sẵn RAM cache + Redis cache rồi rút lui -> cả hai cache phải bị xoá ngay
    lp_common.set_to_cache(f"overview_v3_{LEARNER_ID}", {"cached": True}, ttl_seconds=120)
    fake_redis.store[_key(LEARNER_ID, "overview")] = '{"cached":true}'
    fake_redis.store[_key(LEARNER_ID, "next-step")] = '{"cached":true}'

    wd = client.post(
        "/api/v1/test-practice/learning-profile/research-consent",
        json={"action": "withdraw", "consent_version": "v1"},
    )
    assert wd.status_code == 200
    assert wd.json()["data"]["status"] == "withdrawn"
    assert lp_common.get_from_cache(f"overview_v3_{LEARNER_ID}") is None
    assert _key(LEARNER_ID, "overview") not in fake_redis.store
    assert _key(LEARNER_ID, "next-step") not in fake_redis.store
    assert fake_db.tables["experiment_assignments"][0]["withdrawn_at"] is not None
