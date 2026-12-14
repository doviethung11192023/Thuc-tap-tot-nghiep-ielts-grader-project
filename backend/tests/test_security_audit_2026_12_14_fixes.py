"""Chặn tái phát 2 lỗi của đợt rà soát bảo mật 2026-12-14 (docs/security-audit-stride-owasp-2026-12-14.md).

#1 Learner chấm lại AI không giới hạn (bản mới thay điểm chính thức, mỗi lần tốn một lượt LLM).
   Luật mới: tối đa 2 lần AI chấm xong mỗi bài (chính thức + 1 phúc khảo), lần lỗi không tính.
#3 Tài khoản bị khoá (is_active=false) vẫn gọi được route Learner dùng get_current_user.
"""
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.endpoints.student_practice import submissions_ai
from app.api.endpoints.student_practice.tutor import router as tutor_router
from app.core.domain_errors import ConflictError, DomainError
from app.core.security import User, get_current_user, get_optional_user
from app.main import domain_error_handler
from app.services.grading import attempt_retry_service as retry

NOW = datetime(2026, 12, 14, 12, 0, tzinfo=timezone.utc)


def _ai(status: str, minutes_ago: int = 60, official: bool = False) -> dict:
    return {"evaluator_type": "ai", "status": status, "is_official": official,
            "created_at": (NOW - timedelta(minutes=minutes_ago)).isoformat()}


def _status(attempt_status: str, evaluations: list[dict]) -> dict:
    """evaluations: mới nhất trước, như _evaluations trả về."""
    with patch.object(retry, "_evaluations", return_value=evaluations):
        return retry.learner_regrade_status({"id": "a1", "status": attempt_status}, now=NOW)


def test_scored_attempt_gets_exactly_one_appeal():
    first = _status("scored", [_ai("done", official=True)])
    assert first["allowed"] and first["left"] == 1
    after_appeal = _status("scored", [_ai("done", 5, official=True), _ai("done", 60)])
    assert not after_appeal["allowed"] and after_appeal["left"] == 0


def test_failed_gradings_do_not_use_up_turns():
    res = _status("grading_failed", [_ai("failed", 1), _ai("failed", 30), _ai("done", 60, official=True)])
    assert res["allowed"] and res["left"] == 1
    assert _status("grading_failed", [_ai("failed", 1)])["left"] == 2


def test_grading_failed_after_both_turns_used_is_blocked():
    assert not _status("grading_failed", [_ai("failed", 1), _ai("done", 30), _ai("done", 60)])["allowed"]


def test_fresh_grading_blocked_but_stuck_or_failed_grading_allowed():
    assert not _status("grading", [_ai("pending", 20)])["allowed"]
    assert _status("grading", [_ai("pending", 26)])["allowed"]
    assert _status("grading", [_ai("failed", 1)])["allowed"]
    assert _status("grading", [])["allowed"]


def test_expert_official_score_blocks_ai_appeal():
    expert = {"evaluator_type": "expert", "status": "done", "is_official": True, "created_at": NOW.isoformat()}
    assert not _status("scored", [expert, _ai("done")])["allowed"]


@pytest.mark.parametrize("status", ["waiting_expert", "in_progress", "submitted", "no_speech"])
def test_other_statuses_are_blocked(status):
    assert not _status(status, [_ai("done")])["allowed"]


def test_ensure_raises_conflict_with_reason():
    with patch.object(retry, "_evaluations", return_value=[_ai("done", 5), _ai("done", 60)]):
        with pytest.raises(ConflictError, match="hết lượt"):
            retry.ensure_learner_can_retry({"id": "a1", "status": "scored"}, now=NOW)


def _retry_client(user: User, attempt: dict) -> tuple[TestClient, list, list]:
    app = FastAPI()
    app.add_exception_handler(DomainError, domain_error_handler)
    app.state.redis = None
    app.dependency_overrides[get_optional_user] = lambda: user
    app.include_router(submissions_ai.router)
    jobs: list = []
    patches = [
        patch.object(submissions_ai, "get_owned_attempt", return_value=attempt),
        patch.object(submissions_ai, "create_retry_job", side_effect=lambda a, s, e: jobs.append(e) or {"runs": []}),
        patch.object(retry, "_evaluations", return_value=[_ai("done", 5), _ai("done", 60)]),
    ]
    for p in patches:
        p.start()
    return TestClient(app), jobs, patches


@pytest.mark.parametrize("role,expected,jobs_created", [("learner", 409, 0), ("admin", 200, 1)])
def test_retry_endpoint_blocks_learner_without_turns_but_not_admin(role, expected, jobs_created):
    attempt = {"id": "a1", "skill": "writing", "status": "scored", "learner_id": "u1"}
    client, jobs, patches = _retry_client(User(id="u1", role=role, is_active=True), attempt)
    try:
        res = client.post("/attempts/a1/retry-ai-grading")
    finally:
        for p in patches:
            p.stop()
    assert res.status_code == expected
    assert len(jobs) == jobs_created


def test_inactive_learner_is_blocked_from_tutor_routes():
    app = FastAPI()
    app.add_exception_handler(DomainError, domain_error_handler)
    app.state.redis = None
    app.dependency_overrides[get_current_user] = lambda: User(id="u-locked", role="learner", is_active=False)
    app.include_router(tutor_router, prefix="/test-practice")
    res = TestClient(app).get("/test-practice/tutor/session/a1")
    assert res.status_code == 403


class _FakeUpdate:
    """db().table('attempts').update(...).eq(...).eq(...).execute().data"""
    def __init__(self, rows): self.rows, self.filters = rows, []
    def table(self, _name): return self
    def update(self, _values): return self
    def eq(self, col, val): self.filters.append((col, val)); return self
    def execute(self): return type("R", (), {"data": self.rows})()


def test_concurrent_second_click_loses_the_claim():
    lost = _FakeUpdate([])
    with patch.object(retry, "db", return_value=lost):
        with pytest.raises(ConflictError):
            retry._claim_for_retry("a1", "scored")
    assert ("status", "scored") in lost.filters
    won = _FakeUpdate([{"id": "a1"}])
    with patch.object(retry, "db", return_value=won):
        retry._claim_for_retry("a1", "scored")
