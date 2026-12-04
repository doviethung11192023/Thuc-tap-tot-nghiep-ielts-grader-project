"""Regression tests verifying parallelized result view builders preserve exact contracts."""
from typing import Any
import pytest

from app.services.writing import writing_result_views as wrv
from app.services.listening_reading import lr_result_views as lrv


class _FakeResp:
    def __init__(self, data: Any) -> None:
        self.data = data


class _FakeQuery:
    def __init__(self, rows: Any) -> None:
        self._rows = rows

    def select(self, *_a: Any, **_k: Any) -> "_FakeQuery":
        return self

    def eq(self, *_a: Any, **_k: Any) -> "_FakeQuery":
        return self

    def order(self, *_a: Any, **_k: Any) -> "_FakeQuery":
        return self

    def is_(self, *_a: Any, **_k: Any) -> "_FakeQuery":
        return self

    def limit(self, *_a: Any, **_k: Any) -> "_FakeQuery":
        return self

    def execute(self) -> _FakeResp:
        return _FakeResp(self._rows)


class _FakeDb:
    def __init__(self, tables: dict[str, Any]) -> None:
        self._tables = tables

    def table(self, name: str) -> _FakeQuery:
        return _FakeQuery(self._tables.get(name, []))


def test_build_attempt_summary_parallel_contract(monkeypatch: pytest.MonkeyPatch) -> None:
    fake_db = _FakeDb({"tests": [{"title": "Writing Test 1"}]})
    monkeypatch.setattr(wrv, "db", lambda: fake_db)
    monkeypatch.setattr(
        wrv,
        "_load_evaluations",
        lambda _aid: (
            {"id": "eval-1", "status": "done", "overall_band": 6.5, "evaluator_type": "ai", "created_at": "2026-12-01"},
            {"id": "eval-1", "status": "done", "overall_band": 6.5, "evaluator_type": "ai", "created_at": "2026-12-01"},
        ),
    )
    monkeypatch.setattr(wrv, "_review_request_meta", lambda _aid: (None, None))
    monkeypatch.setattr(
        wrv,
        "_essays_with_task",
        lambda _aid: [
            {
                "id": "e1",
                "task_no": 1,
                "word_count": 160,
                "content": "Essay text",
                "writing_tasks": {"task_type": "task1", "task_prompt": "Describe chart", "min_words": 150},
            }
        ],
    )
    monkeypatch.setattr(
        wrv,
        "_task_scores_and_comments",
        lambda _eid: ({1: {"task_response": 6.5, "coherence_cohesion": 6.5, "lexical_resource": 6.5, "grammatical_range_and_accuracy": 6.5, "overall_band": 6.5}}, {}),
    )
    monkeypatch.setattr(
        wrv,
        "_runs",
        lambda _eid: {1: {"status": "done", "output": {"task_subtype": "line_graph", "criteria_analysis": {"tr": {"strengths": ["Clear overview"], "areas_to_improve": ["More comparisons"]}}}}},
    )
    monkeypatch.setattr(wrv, "chart_image_url", lambda _k: None)

    out = wrv.build_attempt_summary({"id": "att-1", "test_id": "t-1", "mode": "practice", "status": "scored"})
    assert out["title"] == "Writing Test 1"
    assert out["overall_band"] == 6.5
    assert out["writing"]["grading_done"] is True
    assert len(out["writing"]["tasks"]) == 1
    assert out["writing"]["tasks"][0]["status"] == "completed"
    assert out["writing"]["tasks"][0]["strengths"] == ["Clear overview"]


def test_build_lr_summary_and_detail_parallel_contract(monkeypatch: pytest.MonkeyPatch) -> None:
    fake_db = _FakeDb(
        {
            "tests": [{"title": "Reading Test 9"}],
            "answers": [
                {"question_id": "q1", "answer": "TRUE", "is_correct": True, "questions": {"question_groups": {"question_type": "tfng"}}},
                {"question_id": "q2", "answer": "FALSE", "is_correct": False, "questions": {"question_groups": {"question_type": "tfng"}}},
            ],
            "attempt_sections": [{"section_id": "s1"}],
        }
    )
    monkeypatch.setattr(lrv, "db", lambda: fake_db)
    monkeypatch.setattr(lrv, "load_lr_test", lambda _tid: {"id": _tid, "title": "Reading Test 9"})
    monkeypatch.setattr(lrv, "build_lr_sections", lambda _t, **_kw: [{"order_no": 1, "question_groups": []}])

    attempt = {
        "id": "att-r1",
        "test_id": "t-r1",
        "skill": "reading",
        "mode": "practice",
        "status": "scored",
        "lr_band": 7.0,
        "raw_score": 1,
        "question_count": 2,
    }
    summary = lrv.build_lr_summary(attempt)
    assert summary["title"] == "Reading Test 9"
    assert summary["overall_band"] == 7.0
    assert summary["task_formats_result"][0]["correct_answers"] == 1

    detail = lrv.build_lr_detail(attempt)
    assert detail["title"] == "Reading Test 9"
    assert detail["overall_band"] == 7.0
    assert len(detail["sections"]) == 1
