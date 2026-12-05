"""Unit tests for P1 performance caching and Cache-Control headers."""
import asyncio

import pytest

from ai_services_test_support import ADMIN_ID, client, fake_db, fake_engine  # noqa: F401
from app.core.learning_profile_redis_cache import (
    get_or_load_user_profile,
    invalidate_user_profile_redis,
)
from app.main import app


class _MemoryRedis:
    def __init__(self):
        self.store: dict[str, str] = {}

    async def get(self, key: str):
        return self.store.get(key)

    async def setex(self, key: str, _ttl: int, value: str):
        self.store[key] = value
        return True

    async def delete(self, *keys: str):
        removed = 0
        for key in keys:
            if key in self.store:
                del self.store[key]
                removed += 1
        return removed


@pytest.fixture
def mem_redis():
    prev = getattr(app.state, "redis", None)
    redis = _MemoryRedis()
    app.state.redis = redis
    yield redis
    if prev is None:
        if hasattr(app.state, "redis"):
            delattr(app.state, "redis")
    else:
        app.state.redis = prev


def test_admin_prompts_cached_and_invalidated_on_mutations(client, fake_engine, mem_redis):
    fake_engine.routes[("GET", "/admin/prompts")] = [{"name": "writing/task2/grade", "production_version": 3}]
    fake_engine.routes[("POST", "/admin/prompts/versions")] = {"name": "writing/task2/grade", "version": 8}
    fake_engine.routes[("PUT", "/admin/prompts/production")] = {
        "name": "writing/task2/grade",
        "previous_version": 3,
        "version": 8,
    }

    assert client.get("/api/v1/admin/prompts").status_code == 200
    assert client.get("/api/v1/admin/prompts").status_code == 200
    assert len(fake_engine.by_path("/admin/prompts")) == 1

    body = {
        "name": "writing/task2/grade",
        "prompt": [{"role": "system", "content": "Hi {{essay}}"}],
        "config": {"model": "qwen3.7-plus", "temperature": 0.1},
    }
    assert client.post("/api/v1/admin/prompts/versions", json=body).status_code == 201
    assert client.get("/api/v1/admin/prompts").status_code == 200
    assert len(fake_engine.by_path("/admin/prompts")) == 2

    assert client.put("/api/v1/admin/prompts/production", json={"name": "writing/task2/grade", "version": 8}).status_code == 200
    assert client.get("/api/v1/admin/prompts").status_code == 200
    assert len(fake_engine.by_path("/admin/prompts")) == 3


def test_learning_profile_redis_helper_caches_and_invalidates():
    redis = _MemoryRedis()
    calls = {"count": 0}

    def loader():
        calls["count"] += 1
        return {"overall_band": 7.0, "calls": calls["count"]}

    async def scenario():
        first = await get_or_load_user_profile(redis, ADMIN_ID, "overview", loader, ttl_seconds=45)
        second = await get_or_load_user_profile(redis, ADMIN_ID, "overview", loader, ttl_seconds=45)
        assert first == second == {"overall_band": 7.0, "calls": 1}

        await invalidate_user_profile_redis(redis, ADMIN_ID)
        third = await get_or_load_user_profile(redis, ADMIN_ID, "overview", loader, ttl_seconds=45)
        assert third["calls"] == 2

    asyncio.run(scenario())


def test_published_tests_and_content_include_cache_control(client, mem_redis, monkeypatch):
    from app.api.endpoints.student_practice import attempts, catalog
    from app.services.practice import practice_catalog

    monkeypatch.setattr(
        practice_catalog,
        "list_tests",
        lambda *_args: {"items": [], "total": 0, "page": 1, "limit": 12},
    )
    res_tests = client.get("/api/v1/test-practice/tests")
    assert res_tests.status_code == 200
    assert "max-age=300" in res_tests.headers.get("cache-control", "")

    monkeypatch.setattr(attempts, "resolve_test", lambda *_args: {"id": "t-1", "skill": "reading", "status": "published", "allowed_mode": "practice"})
    monkeypatch.setattr(attempts, "_load_published_content", lambda *_args: {"sections": [{"id": "s1"}]})
    res_content = client.get("/api/v1/test-practice/tests/t-1/content")
    assert res_content.status_code == 200
    assert "max-age=300" in res_content.headers.get("cache-control", "")
    assert catalog is not None
