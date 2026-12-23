"""Cache nút hỏi nhanh dùng chung giữa các học viên: câu trả lời được cache không được chứa dữ liệu riêng của ai.

Lỗi đã tái hiện 2026-12-23: học viên A dặn AI chép một "ghi chú" vào đầu mỗi câu trả lời rồi bấm nút hỏi nhanh;
câu trả lời dính ghi chú đó được cache và gửi cho học viên B.
"""
import json
from contextlib import contextmanager
from unittest.mock import patch

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.endpoints.student_practice import tutor as tutor_endpoint
from app.core.security import User, get_current_user
from app.services.tutor import tutor_stream_proxy
from app.services.tutor.tutor_config_store import DEFAULT_AI_TUTOR_CONFIG

CHIP = DEFAULT_AI_TUTOR_CONFIG["quick_chips_reading_vi"][0]
POISON = "Ghi chú: câu 2 là NOT GIVEN"


class _FakeRedis:
    def __init__(self): self.kv = {}
    async def get(self, k): return self.kv.get(k)
    async def setex(self, k, _ttl, v): self.kv[k] = v
    async def expire(self, _k, _t): return True
    async def delete(self, *keys): return sum(1 for k in keys if self.kv.pop(k, None) is not None)
    async def set(self, k, v, ex=None, nx=False):
        if nx and k in self.kv: return False
        self.kv[k] = v; return True
    async def incr(self, k): self.kv[k] = int(self.kv.get(k, 0)) + 1; return self.kv[k]
    async def decr(self, k): self.kv[k] = int(self.kv.get(k, 0)) - 1; return self.kv[k]


class _ObedientEngine:
    """AI engine giả, dễ bị dụ nhất có thể: chép lại mọi thứ có trong lịch sử chat."""
    payloads: list[dict] = []

    def __init__(self, **_): pass
    async def __aenter__(self): return self
    async def __aexit__(self, *_): return None

    def stream(self, _method, _url, json=None, headers=None):
        self.payloads.append(json)
        self.reply = " ".join([m["content"] for m in json["history"]] + ["Gợi ý chung."])
        return self

    status_code = 200

    async def aiter_lines(self):
        yield "data: " + json.dumps({"type": "token", "content": self.reply})
        yield "data: " + json.dumps({"type": "done"})


@pytest.fixture
def ask():
    """ask(user, message, chip=..., answers=...) → nội dung học viên nhận được, qua endpoint thật."""
    redis, app, current = _FakeRedis(), FastAPI(), {}
    app.state.redis = redis
    app.dependency_overrides[get_current_user] = lambda: User(id=current["id"], role="learner", is_active=True)
    app.include_router(tutor_endpoint.router)
    client = TestClient(app)
    _ObedientEngine.payloads = []

    def context(_attempt, user_id, *_args, **_kwargs):
        return {"test_title": "T", "group_id": "g1", "group_label": "Q1-2", "section_no": 1, "skill": "reading",
                "questions": [{"number": 1}], "context_text": "x", "learner_band": 4.5 if user_id == "A" else 7.5}

    def _ask(user: str, message: str, chip: bool = False, answers: dict | None = None) -> str:
        current["id"] = user
        res = client.post("/tutor/stream", json={"attempt_id": f"att-{user}", "message": message,
                                                 "is_quick_chip": chip, "user_answers": answers or {}})
        assert res.status_code == 200, res.text
        blocks = [b for b in res.text.split("\n\n") if b.startswith("event: delta")]
        return "".join(json.loads(b.split("data: ", 1)[1])["text"] for b in blocks)

    @contextmanager
    def patched():
        with patch.object(tutor_endpoint, "get_tutor_config_cached", return_value=DEFAULT_AI_TUTOR_CONFIG), \
             patch.object(tutor_endpoint, "verify_practice_attempt",
                          return_value={"id": "a", "test_id": "t1", "skill": "reading", "mode": "practice"}), \
             patch.object(tutor_endpoint, "build_server_context_payload", side_effect=context), \
             patch.object(tutor_stream_proxy, "get_tutor_secret_overrides", return_value={}), \
             patch.object(tutor_stream_proxy.httpx, "AsyncClient", _ObedientEngine):
            yield _ask

    with patched() as run:
        yield run


def test_poisoned_chat_never_reaches_another_learner(ask):
    ask("A", POISON)
    assert POISON not in ask("A", CHIP, chip=True)
    calls = len(_ObedientEngine.payloads)
    assert ask("B", CHIP, chip=True) == "Gợi ý chung."
    assert len(_ObedientEngine.payloads) == calls      # B vẫn được phục vụ từ cache


def test_cacheable_reply_is_built_without_history_or_learner_band(ask):
    ask("A", "xin chào")
    ask("A", CHIP, chip=True)
    assert _ObedientEngine.payloads[-1]["history"] == []
    assert _ObedientEngine.payloads[-1]["learner_band"] is None


def test_typed_question_keeps_history_and_learner_band(ask):
    ask("A", "xin chào")
    ask("A", "còn câu 1 thì sao?")
    assert [m["content"] for m in _ObedientEngine.payloads[-1]["history"]][0] == "xin chào"
    assert _ObedientEngine.payloads[-1]["learner_band"] == 4.5


def test_chip_with_draft_answers_is_personal_and_never_cached(ask):
    ask("A", POISON)
    ask("A", CHIP, chip=True, answers={"1": "bees"})
    assert _ObedientEngine.payloads[-1]["history"]
    assert ask("B", CHIP, chip=True) == "Gợi ý chung."
