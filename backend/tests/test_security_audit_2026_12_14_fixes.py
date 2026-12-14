"""Chặn tái phát 2 lỗi của đợt rà soát bảo mật 2026-12-14 (docs/security-audit-stride-owasp-2026-12-14.md).

#1 Learner chấm lại AI bài đã có điểm (bản mới thay điểm chính thức, mỗi lần tốn một lượt LLM).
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


def _eval(status: str, minutes_ago: int) -> dict:
    return {"status": status, "created_at": (NOW - timedelta(minutes=minutes_ago)).isoformat()}


def _check(attempt_status: str, latest: dict | None) -> None:
    with patch.object(retry, "_latest_ai_evaluation", return_value=latest):
        retry.ensure_learner_can_retry({"id": "a1", "status": attempt_status}, now=NOW)


@pytest.mark.parametrize("status", ["scored", "waiting_expert", "in_progress", "submitted", "no_speech"])
def test_learner_cannot_retry_attempt_that_is_not_failed_or_grading(status):
    with pytest.raises(ConflictError):
        _check(status, _eval("done", 60))


def test_learner_can_retry_failed_attempt():
    _check("grading_failed", _eval("failed", 1))


def test_learner_cannot_retry_while_grading_is_fresh():
    with pytest.raises(ConflictError):
        _check("grading", _eval("pending", 20))


def test_learner_can_retry_stuck_grading():
    _check("grading", _eval("pending", 26))


def test_learner_can_retry_grading_whose_latest_evaluation_failed_or_missing():
    _check("grading", _eval("failed", 1))
    _check("grading", None)


def _retry_client(user: User, attempt: dict) -> tuple[TestClient, list, list]:
    app = FastAPI()
    app.add_exception_handler(DomainError, domain_error_handler)
    app.state.redis = None
    app.dependency_overrides[get_optional_user] = lambda: user
    app.include_router(submissions_ai.router)
    jobs: list = []
    patches = [
        patch.object(submissions_ai, "get_owned_attempt", return_value=attempt),
        patch.object(submissions_ai, "create_retry_job", side_effect=lambda a, s: jobs.append(a) or {"runs": []}),
        patch.object(retry, "_latest_ai_evaluation", return_value={"status": "done", "created_at": NOW.isoformat()}),
    ]
    for p in patches:
        p.start()
    return TestClient(app), jobs, patches


@pytest.mark.parametrize("role,expected,jobs_created", [("learner", 409, 0), ("admin", 200, 1)])
def test_retry_endpoint_blocks_learner_on_scored_attempt_but_not_admin(role, expected, jobs_created):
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
