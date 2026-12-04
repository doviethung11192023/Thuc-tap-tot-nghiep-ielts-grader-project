"""Tests for MoonBot Site Guide backend endpoints, role scoping, NullRedisCache safety & telemetry isolation."""
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.endpoints.guide import (
    resolve_effective_guide_role,
    router as guide_router,
    validate_guide_actions,
)
from app.services.guide.guide_kb_builder import build_guide_knowledge
from app.services.guide.guide_quota_and_cache import consume_guide_quota
from app.services.tutor import tutor_quota_and_stats
from app.services.tutor.tutor_telemetry_store import get_llm_telemetry_report, record_llm_turn_telemetry


class NullRedisCache:
    """Mimics NullRedisCache returned when Redis is unavailable."""

    async def get(self, _key: str):
        return None

    async def incr(self, _key: str):
        return 0

    async def set(self, *_args, **_kwargs):
        return False


def test_guide_stream_rejects_unauthenticated():
    app = FastAPI()
    app.include_router(guide_router, prefix="/api/v1/guide")
    client = TestClient(app)
    resp = client.post("/api/v1/guide/stream", json={"message": "Hello", "current_path": "/learning-profile"})
    assert resp.status_code in (401, 403)


def test_role_escalation_is_blocked():
    assert resolve_effective_guide_role("learner", "admin") == "student"
    assert resolve_effective_guide_role("learner", "expert") == "student"
    assert resolve_effective_guide_role("expert", "admin") == "expert"
    assert resolve_effective_guide_role("expert", "student") == "student"
    assert resolve_effective_guide_role("admin", "student") == "student"
    assert resolve_effective_guide_role("admin", "admin") == "admin"


def test_validate_guide_actions_defense_in_depth():
    safe = validate_guide_actions(
        [
            {"type": "nav", "id": "/admin/settings", "label": "Admin"},
            {"type": "nav", "id": "/test-practice?foo=bar", "label": "BadQuery"},
            {"type": "nav", "id": "/test-practice?tab=by-type", "label": "Theo dạng"},
            {"type": "spotlight", "id": "lp-banner", "label": "<b>Mục tiêu</b>"},
            {"type": "spotlight", "id": "admin-kpi-overview", "label": "AdminKPI"},
            {"type": "tour", "id": "tour-learning-profile", "label": "Tour"},
            {"type": "tour", "id": "tour-test-practice", "label": "FourthIgnored"},
        ],
        allowed_routes=["/learning-profile", "/test-practice"],
        allowed_targets=["lp-banner"],
        allowed_tours=["tour-learning-profile", "tour-test-practice"],
    )
    assert len(safe) == 3
    assert safe[0] == {"type": "nav", "id": "/test-practice?tab=by-type", "label": "Theo dạng"}
    assert safe[1] == {"type": "spotlight", "id": "lp-banner", "label": "bMục tiêu/b"}
    assert safe[2] == {"type": "tour", "id": "tour-learning-profile", "label": "Tour"}


def test_student_kb_excludes_admin_and_includes_negative_capabilities():
    kb = build_guide_knowledge("student")
    assert kb["role"] == "student"
    assert "/admin/settings" not in kb["allowed_routes"]
    assert "Negative Capabilities" in kb["kb_markdown"]
    assert "iOS/Android" in kb["kb_markdown"]


@pytest.mark.asyncio
async def test_null_redis_cache_does_not_bypass_quota():
    rc = NullRedisCache()
    uid = "test-null-redis-user-1"
    for _ in range(2):
        ok, _ = await consume_guide_quota(rc, uid, hourly_limit=2)
        assert ok is True
    ok3, q3 = await consume_guide_quota(rc, uid, hourly_limit=2)
    assert ok3 is False
    assert q3["remaining"] == 0

    uid2 = "test-tutor-null-redis-user-1"
    ok_t1, _ = await tutor_quota_and_stats.consume_quota(rc, uid2, hourly_limit=1)
    ok_t2, _ = await tutor_quota_and_stats.consume_quota(rc, uid2, hourly_limit=1)
    assert ok_t1 is True
    assert ok_t2 is False


@pytest.mark.asyncio
async def test_telemetry_namespaces_are_strictly_isolated():
    await record_llm_turn_telemetry(
        None,
        namespace="guide",
        data={
            "message_id": "g-msg-1",
            "skill": "guide",
            "provider": "qwen",
            "model": "qwen-flash",
            "prompt_tokens": 120,
            "completion_tokens": 45,
            "total_tokens": 165,
            "question_preview": "Hỏi Overall",
            "answer_preview": "Overall làm tròn 0.5",
        },
    )
    guide_rep = await get_llm_telemetry_report(None, "guide")
    tutor_rep = await get_llm_telemetry_report(None, "tutor")
    assert guide_rep["namespace"] == "guide"
    assert guide_rep["total_tokens_today"] >= 165
    assert any(tr["message_id"] == "g-msg-1" for tr in guide_rep["recent_traces"])
    assert not any(tr["message_id"] == "g-msg-1" for tr in tutor_rep["recent_traces"])
