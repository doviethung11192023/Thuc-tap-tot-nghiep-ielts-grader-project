"""Regression tests FIX-01..FIX-12 for unified Learning Profile personalization & anti-blank guards."""
from datetime import date, datetime, timedelta, timezone
from types import SimpleNamespace

from app.services.admin import learner_audit_service, learner_audit_trace
from app.services.learner_journey import current_band_calculator, journey_data_readers, question_ability_elo_model
from app.services.learning_profile import (
    adaptive_streak_service,
    common,
    learner_badges_service,
    overview_aggregator,
    question_type_aggregator,
    roadmap_aggregator,
    roadmap_matcher,
    valid_study_day,
)
from app.services.practice import learning_profile_readers
from app.services.practice.learning_profile_readers import DEFAULT_ROADMAP_CONFIG

TZ_VN = timezone(timedelta(hours=7))


def _goal(inp: float = 5.5, target: float = 7.0) -> dict:
    return {
        "input_band": inp,
        "target_overall": target,
        "target_listening": target,
        "target_reading": target,
        "target_writing": target,
        "target_speaking": 6.5,
        "test_date": (datetime.now(TZ_VN).date() + timedelta(days=80)).isoformat(),
        "weekly_study_days": 3,
        "daily_target_minutes": 15,
    }


def _pt_test(tid: str, title: str, skill: str = "listening", allowed_mode: str = "practice", qt_counts: dict | None = None, diff: str = "medium") -> dict:
    qtc = qt_counts or {"completion": 24, "multiple_choice": 16}
    return {
        "id": tid, "title": title, "skill": skill, "allowed_mode": allowed_mode,
        "difficulty": diff, "question_type_counts": qtc, "total_questions": sum(qtc.values()),
    }


class _FakeTableQuery:
    def __init__(self, rows: list[dict]):
        self._rows = rows

    def select(self, *a, **kw): return self
    def eq(self, *a, **kw): return self
    def neq(self, *a, **kw): return self
    def in_(self, *a, **kw): return self
    def order(self, *a, **kw): return self
    def range(self, a: int, b: int): return self
    @property
    def not_(self): return self
    def is_(self, *a, **kw): return self
    def like(self, *a, **kw): return self
    def or_(self, *a, **kw): return self
    def execute(self): return SimpleNamespace(data=list(self._rows), count=len(self._rows))


def _fake_db(tables: dict[str, list[dict]]):
    return SimpleNamespace(table=lambda name: _FakeTableQuery(tables.get(name, [])))


def test_fix_01_anti_blank_current_band_ignores_zero_and_invalid_attempts():
    attempts = [
        {"id": "a-blank", "skill": "reading", "mode": "mock", "status": "scored", "band": 0.0, "question_count": 40, "answered_non_empty": 0, "is_valid_study": False, "submitted_at": "2026-11-28T10:00:00+00:00"},
        {"id": "a-short-w", "skill": "writing", "mode": "practice", "status": "scored", "band": 2.0, "word_count": 60, "is_valid_study": False, "submitted_at": "2026-11-28T09:00:00+00:00"},
        {"id": "a-valid", "skill": "reading", "mode": "practice", "status": "scored", "band": 6.5, "question_count": 40, "answered_non_empty": 30, "is_valid_study": True, "submitted_at": "2026-11-27T10:00:00+00:00"},
    ]
    res = current_band_calculator.skill_band([a for a in attempts if a["skill"] == "reading"])
    assert res["band"] == 6.5
    assert res["attempts_used"] == 1
    assert current_band_calculator._is_quality_band_attempt(attempts[1]) is False


def test_fix_02_daily_minutes_and_streak_blocked_reason():
    today = date(2026, 11, 29)
    ts = "2026-11-29T08:00:00+07:00"
    end = "2026-11-29T08:25:00+07:00"
    attempts = [
        {"id": "blank-1", "skill": "reading", "mode": "mock", "status": "scored", "band": 0.0, "started_at": ts, "submitted_at": end},
    ]
    qmap = {"blank-1": {"answered_non_empty": 0, "word_count": 0}}
    daily = common.compute_daily_active_minutes(attempts, quality_map=qmap)
    assert daily == {}

    streak = adaptive_streak_service.compute_adaptive_streak(
        attempts, daily, _goal(), today_vn=today, state={}, quality_map=qmap,
    )
    assert streak["today_met"] is False
    assert streak["today_invalid_attempts"] == 1
    assert streak["today_blocked_reason"]
    assert streak["today_progress_pct"] <= 90


def test_fix_03_ssot_donut_sum_equals_kpi_total_and_submissions(monkeypatch):
    ts1 = "2026-11-25T10:00:00+07:00"
    ts2 = "2026-11-26T10:00:00+07:00"
    attempts = [
        {"id": "v1", "test_id": "t1", "skill": "listening", "mode": "practice", "status": "scored", "band": 4.0, "question_count": 40, "started_at": ts1, "submitted_at": "2026-11-25T10:20:00+07:00"},
        {"id": "v2", "test_id": "t2", "skill": "writing", "mode": "practice", "status": "scored", "band": 5.5, "started_at": ts2, "submitted_at": "2026-11-26T10:30:00+07:00"},
        {"id": "inv0", "test_id": "t3", "skill": "reading", "mode": "mock", "status": "scored", "band": 0.0, "question_count": 40, "started_at": ts2, "submitted_at": "2026-11-26T11:00:00+07:00"},
        {"id": "invw", "test_id": "t4", "skill": "writing", "mode": "practice", "status": "scored", "band": 3.0, "started_at": ts2, "submitted_at": "2026-11-26T12:00:00+07:00"},
        {"id": "wait1", "test_id": "t5", "skill": "speaking", "mode": "practice", "status": "waiting_expert", "preliminary_band": 5.0, "started_at": ts2, "submitted_at": "2026-11-26T13:00:00+07:00"},
    ]
    qmap = {
        "v1": {"answered_non_empty": 20, "word_count": 0},
        "v2": {"answered_non_empty": 0, "word_count": 260},
        "inv0": {"answered_non_empty": 0, "word_count": 0},
        "invw": {"answered_non_empty": 0, "word_count": 40},
        "wait1": {"answered_non_empty": 0, "word_count": 0},
    }
    monkeypatch.setattr(overview_aggregator, "get_from_cache", lambda k: None)
    monkeypatch.setattr(overview_aggregator, "set_to_cache", lambda *a, **kw: None)
    monkeypatch.setattr(overview_aggregator, "get_user_attempts", lambda uid: attempts)
    monkeypatch.setattr(overview_aggregator, "get_learner_goal", lambda uid: _goal())
    monkeypatch.setattr(overview_aggregator, "load_attempt_quality_map", lambda uid, atts: qmap)
    monkeypatch.setattr(overview_aggregator, "get_gamification_state", lambda uid: {})
    monkeypatch.setattr(overview_aggregator, "sync_new_badge_notifications", lambda *a, **kw: None)
    monkeypatch.setattr(overview_aggregator, "compute_current_bands", lambda uid, atts: {
        "current_bands": {
            "listening": {"band": 4.0, "source": "practice", "attempts_used": 1, "low_confidence": False},
            "reading": {"band": None, "source": "insufficient", "attempts_used": 0, "low_confidence": True},
            "writing": {"band": 5.5, "source": "practice", "attempts_used": 1, "low_confidence": False},
            "speaking": {"band": None, "source": "insufficient", "attempts_used": 0, "low_confidence": True},
            "overall": 4.5,
        },
        "exam": {"test_date": "2027-02-17", "days_remaining": 80, "exam_soon": False},
        "goal_set": True,
    })
    monkeypatch.setattr(overview_aggregator, "get_user_answers_cached", lambda uid, ids: [])
    monkeypatch.setattr(overview_aggregator, "compute_question_type_accuracy", lambda uid, atts, quality_map=None: {"report": []})
    monkeypatch.setattr(roadmap_aggregator, "get_roadmap_config_cached", lambda: dict(DEFAULT_ROADMAP_CONFIG))
    monkeypatch.setattr(roadmap_aggregator, "get_all_published_tests", lambda: [_pt_test("pt1", "Listening 6")])
    monkeypatch.setattr(roadmap_aggregator, "get_user_answers_cached", lambda uid, ids: [])
    monkeypatch.setattr(roadmap_aggregator, "get_user_criteria_cached", lambda uid, ids: [])

    out = overview_aggregator.compute_learning_profile_overview("u-ssot")
    assert sum(d["value"] for d in out["donut_data"]) == out["kpis"]["total_tests_taken"] == out["dashboard_stats"]["total_submissions"] == 2
    assert out["goals"]["confidence_label"] == "Đang chẩn đoán (2/4 kỹ năng)"


def test_fix_04_and_05_priority_skill_anchor_and_monday_weekly_pacing(monkeypatch):
    monkeypatch.setattr(roadmap_aggregator, "get_roadmap_config_cached", lambda: dict(DEFAULT_ROADMAP_CONFIG))
    monkeypatch.setattr(roadmap_aggregator, "get_all_published_tests", lambda: [_pt_test("pt1", "Listening 7")])
    monkeypatch.setattr(roadmap_aggregator, "get_user_answers_cached", lambda uid, ids: [])
    monkeypatch.setattr(roadmap_aggregator, "get_user_criteria_cached", lambda uid, ids: [])

    today_vn = datetime.now(TZ_VN).date()
    this_monday = today_vn - timedelta(days=today_vn.weekday())
    last_sunday = this_monday - timedelta(days=1)

    attempts = [
        {"id": "cur-wk", "test_id": "pt1", "skill": "listening", "mode": "practice", "status": "scored", "band": 3.5, "submitted_at": f"{this_monday.isoformat()}T10:00:00+07:00"},
        {"id": "cur-blank", "test_id": "pt2", "skill": "listening", "mode": "mock", "status": "scored", "band": 0.0, "submitted_at": f"{today_vn.isoformat()}T10:00:00+07:00"},
        {"id": "prev-sun", "test_id": "pt3", "skill": "reading", "mode": "practice", "status": "scored", "band": 6.0, "submitted_at": f"{last_sunday.isoformat()}T23:00:00+07:00"},
    ]
    qmap = {
        "cur-wk": {"answered_non_empty": 20, "word_count": 0},
        "cur-blank": {"answered_non_empty": 0, "word_count": 0},
        "prev-sun": {"answered_non_empty": 30, "word_count": 0},
    }
    cb_measured = {
        "listening": {"band": 3.5, "source": "practice", "low_confidence": False},
        "reading": {"band": 6.0, "source": "practice", "low_confidence": False},
        "writing": {"band": 6.0, "source": "practice", "low_confidence": False},
        "speaking": {"band": 5.5, "source": "practice", "low_confidence": False},
        "overall": 4.5,
    }
    rm = roadmap_aggregator.compute_personalized_roadmap("u1", attempts, _goal(), current_bands=cb_measured, quality_map=qmap)
    assert rm["roadmap"]["priority_skill"] == "listening"
    assert rm["roadmap"]["milestones_anchor_source"] == "measured"
    assert rm["study_milestones"][0]["title"].startswith("Chặng 1: 4.5")
    assert rm["roadmap"]["weekly_pacing"]["completed_this_week"] == 1

    cb_empty = {s: {"band": None, "source": "insufficient", "low_confidence": True} for s in ("listening", "reading", "writing", "speaking")}
    rm_input = roadmap_aggregator.compute_personalized_roadmap("u2", [], _goal(inp=5.5, target=7.0), current_bands=cb_empty, quality_map={})
    assert rm_input["roadmap"]["milestones_anchor_source"] == "input"
    assert rm_input["study_milestones"][0]["title"].startswith("Chặng 1: 5.5")

    common._cache["overview_v3_u1"] = (9999999999.0, {"x": 1})
    common._cache["practice_v2_u1"] = (9999999999.0, {"y": 1})
    common.invalidate_user_profile_cache("u1")
    assert "overview_v3_u1" not in common._cache and "practice_v2_u1" not in common._cache


def test_fix_06_to_08_mock_isolation_density_anti_saturation_and_random_mock_slot():
    cfg = dict(DEFAULT_ROADMAP_CONFIG)
    tests = [
        _pt_test("m1", "Mock Listening 1", "listening", "mock", {"completion": 40}),
        _pt_test("p9", "Listening Test 9", "listening", "practice", {"completion": 27, "multiple_choice": 13}),
        _pt_test("p7", "Listening Test 7", "listening", "practice", {"completion": 24, "multiple_choice": 16}),
        _pt_test("p10", "Listening Test 10", "listening", "practice", {"completion": 20, "multiple_choice": 20}),
    ]
    pool = roadmap_matcher.score_candidate_tests("listening", 3.5, 7.0, "completion", False, 80, [], tests, cfg)
    returned_modes = {row["test"]["allowed_mode"] for row in pool}
    assert "mock" not in returned_modes
    scores = [row["score"] for row in pool]
    assert max(scores) < 95
    assert scores[0] > scores[-1]

    trio = roadmap_matcher.select_smart_practice_trio(
        "listening", 3.5, 7.0, "completion", "Completion", False, 80, [], tests, cfg,
    )
    assert len(trio) == 3
    assert [c["action_type"] for c in trio] == ["link", "link", "random_mock"]
    assert all(c["match_score"] < 95 for c in trio)
    assert trio[2]["id"] == "random-mock-listening"
    assert trio[2]["recommended_mode"] == "mock"
    assert trio[2]["link"] == ""


def test_fix_09_question_type_and_badges_enforce_valid_study_guard(monkeypatch):
    monkeypatch.setattr(question_type_aggregator, "get_user_answers_cached", lambda uid, ids: [
        {"attempt_id": "bad", "question_id": "q-bad", "question_type": "completion", "question_subtype": None, "is_correct": False, "answered_non_empty": 0},
        {"attempt_id": "good", "question_id": "q-good", "question_type": "completion", "question_subtype": None, "is_correct": True},
    ])
    qmap = {"bad": {"answered_non_empty": 0, "word_count": 0}, "good": {"answered_non_empty": 10, "word_count": 0}}
    scored = [
        {"id": "bad", "skill": "listening", "status": "scored", "band": 0.0},
        {"id": "good", "skill": "listening", "status": "scored", "band": 6.5},
    ]
    qt = question_type_aggregator.compute_question_type_accuracy("u1", scored, quality_map=qmap)
    assert len(qt["report"]) == 1 and qt["report"][0]["accuracy"] == 100

    badges = learner_badges_service.compute_learner_badges(
        attempts=[{"id": "inv", "skill": "writing", "mode": "practice", "status": "scored", "band": 6.0}],
        streak_data={"current_streak": 0, "longest_streak": 0},
        goal=_goal(inp=5.0, target=7.0),
        predicted_band=5.0,
        question_type_stats=[{"total_questions": 6, "accuracy": 100}],
        quality_map={"inv": {"answered_non_empty": 0, "word_count": 20}},
    )
    by_id = {b["id"]: b for b in badges["badges"]}
    assert by_id["breakthrough_bronze"]["unlocked"] is False
    assert by_id["mastery_gold"]["unlocked"] is False


def test_fix_10_admin_analytics_and_whitebox_audit_parity(monkeypatch):
    uid_r_valid = "11111111-1111-1111-1111-111111111111"
    uid_r_blank = "22222222-2222-2222-2222-222222222222"
    uid_r_short = "33333333-3333-3333-3333-333333333333"
    uid_w_short = "44444444-4444-4444-4444-444444444444"
    cur_ym = datetime.now(TZ_VN).strftime("%Y-%m")
    tables = {
        "profiles": [{"id": "u1", "email": "u1@test.com", "full_name": "U1", "is_active": True, "created_at": "2026-10-01T00:00:00Z"}],
        "learner_profiles": [{"user_id": "u1", "input_band": 5.0, "baseline_source": "placement_test", "target_overall": 7.0, "test_date": "2027-02-01"}],
        "attempt_results": [
            {"attempt_id": uid_r_blank, "learner_id": "u1", "skill": "reading", "mode": "mock", "status": "scored", "band": 0.0, "question_count": 40, "raw_score": 0, "started_at": f"{cur_ym}-05T10:00:00+07:00", "submitted_at": f"{cur_ym}-05T10:05:00+07:00"},
            {"attempt_id": uid_r_short, "learner_id": "u1", "skill": "reading", "mode": "practice", "status": "scored", "band": 4.0, "question_count": 40, "raw_score": 2, "started_at": f"{cur_ym}-04T10:00:00+07:00", "submitted_at": f"{cur_ym}-04T10:20:00+07:00"},
            {"attempt_id": uid_w_short, "learner_id": "u1", "skill": "writing", "mode": "practice", "status": "scored", "band": 4.5, "started_at": f"{cur_ym}-03T10:00:00+07:00", "submitted_at": f"{cur_ym}-03T10:25:00+07:00"},
            {"attempt_id": uid_r_valid, "learner_id": "u1", "skill": "reading", "mode": "practice", "status": "scored", "band": 6.5, "question_count": 40, "raw_score": 28, "started_at": f"{cur_ym}-02T10:00:00+07:00", "submitted_at": f"{cur_ym}-02T10:30:00+07:00"},
        ],
        "answers": (
            [{"attempt_id": uid_r_valid, "answer": "A"} for _ in range(6)]
            + [{"attempt_id": uid_r_short, "answer": "B"} for _ in range(2)]
        ),
        "essays": [{"attempt_id": uid_w_short, "word_count": 45}],
    }
    monkeypatch.setattr(learner_audit_service, "db", lambda: _fake_db(tables))
    monkeypatch.setattr(valid_study_day, "db", lambda: _fake_db(tables))
    monkeypatch.setattr(learner_audit_service, "get_from_cache", lambda k: None)
    monkeypatch.setattr(learner_audit_service, "set_to_cache", lambda *a, **kw: None)
    monkeypatch.setattr(learner_audit_service, "get_roadmap_config_cached", lambda: dict(DEFAULT_ROADMAP_CONFIG))
    monkeypatch.setattr(learner_audit_service, "get_all_published_tests", lambda: [])
    monkeypatch.setattr(learner_audit_service, "_warm_published_tests_bg", lambda: None)

    analytics = learner_audit_service.list_learners_analytics(page=1, limit=10)
    u1_row = analytics["items"][0]
    assert analytics["query_count"] == 5
    assert u1_row["scored_attempts"] == 1
    assert u1_row["skill_bands"]["reading"] == 6.5
    assert u1_row["skill_bands"]["writing"] == 5.0
    assert u1_row["month_tests"] == 1

    monkeypatch.setattr(learner_audit_trace, "db", lambda: _fake_db({"profiles": tables["profiles"]}))
    monkeypatch.setattr(learner_audit_trace, "get_from_cache", lambda k: None)
    monkeypatch.setattr(learner_audit_trace, "set_to_cache", lambda *a, **kw: None)
    monkeypatch.setattr(learner_audit_trace, "get_roadmap_config_cached", lambda: dict(DEFAULT_ROADMAP_CONFIG))
    monkeypatch.setattr(learner_audit_trace, "get_learner_goal", lambda uid: _goal(5.0, 7.0))
    atts = [{"id": "a1", "skill": "reading", "mode": "practice", "status": "scored", "band": 6.5, "question_count": 40, "started_at": "2026-11-28T10:00:00Z", "submitted_at": "2026-11-28T10:30:00Z"}, {"id": "a0", "skill": "reading", "mode": "mock", "status": "scored", "band": 0.0, "question_count": 40, "started_at": "2026-11-29T10:00:00Z", "submitted_at": "2026-11-29T10:05:00Z"}]
    monkeypatch.setattr(learner_audit_trace, "get_user_attempts", lambda uid: atts)
    monkeypatch.setattr(learner_audit_trace, "load_attempt_quality_map", lambda uid, a: {"a1": {"answered_non_empty": 28, "word_count": 0}, "a0": {"answered_non_empty": 0, "word_count": 0}})
    monkeypatch.setattr(learner_audit_trace, "get_all_published_tests", lambda: [_pt_test("r1", "Reading 1", "reading")])
    monkeypatch.setattr(learner_audit_trace, "get_user_answers_cached", lambda uid, ids: [
        {"attempt_id": "a1", "question_type": "tfng", "is_correct": True},
        {"attempt_id": "a0", "question_type": "matching_headings", "is_correct": False},
    ])
    fake_diag = {s: {"current_band": 6.5 if s == "reading" else 5.0, "target_band": 7.0, "gap": 0.5 if s == "reading" else 2.0, "confidence": "low" if s == "reading" else "insufficient", "confidence_label": "ok", "waiting_expert_count": 0, "weakest_item": None} for s in ("listening", "reading", "writing", "speaking")}
    monkeypatch.setattr(learner_audit_trace, "compute_learning_profile_overview", lambda uid: {
        "goals": {}, "skill_diagnostics": fake_diag, "roadmap": {"priority_skill": "reading", "recommended_tests": [], "weekly_pacing": {"days_remaining": 80}},
    })
    monkeypatch.setattr(learner_audit_trace, "compute_learning_profile_test_practice", lambda uid: {"criterion_mastery": {}, "question_type_report": []})

    wb = learner_audit_trace.get_learner_whitebox_audit("u1")
    r_proof = next(s for s in wb["audit_sections"]["br12_band_proof"]["skills"] if s["skill"] == "Reading")
    assert [a["id"] for a in r_proof["included_attempts"]] == ["a1"]
    assert any(a["id"] == "a0" for a in r_proof["excluded_attempts"])
    assert [r["raw_key"] for r in wb["audit_sections"]["ewma_weakness_proof"]] == ["tfng"]


def test_fix_11_lr_answers_excludes_under_5_answered_and_keeps_submitted_at(monkeypatch):
    answer_rows = [
        {"attempt_id": "a-valid", "question_id": f"q{i}", "answer": "ans", "is_correct": True, "questions": {"number": i, "question_groups": {"question_type": "completion"}}}
        for i in range(1, 6)
    ] + [
        {"attempt_id": "a-blank", "question_id": f"qb{i}", "answer": "" if i > 2 else "x", "is_correct": False, "questions": {"number": i, "question_groups": {"question_type": "completion"}}}
        for i in range(1, 6)
    ]
    monkeypatch.setattr(journey_data_readers, "db", lambda: _fake_db({"answers": answer_rows}))
    out = journey_data_readers.lr_answers([
        {"id": "a-valid", "skill": "listening", "status": "scored", "submitted_at": "2026-11-28T10:00:00Z", "is_valid_study": True},
        {"id": "a-blank", "skill": "listening", "status": "scored", "submitted_at": "2026-11-29T10:00:00Z", "is_valid_study": True},
    ])
    assert len(out) == 5
    assert all(row["submitted_at"] == "2026-11-28T10:00:00Z" for row in out)


def test_fix_12_recency_aware_elo_boosts_k_after_long_gap():
    diff = {f"q{i}": 0.0 for i in range(25)}
    seq_no_ts = [{"skill": "reading", "question_type": "tfng", "question_id": f"q{i}", "is_correct": False} for i in range(20)] + [
        {"skill": "reading", "question_type": "tfng", "question_id": "q20", "is_correct": True}
    ]
    base_ts = datetime(2026, 10, 1, 10, 0, tzinfo=timezone.utc)
    seq_same_day = [{**row, "submitted_at": (base_ts + timedelta(hours=idx)).isoformat()} for idx, row in enumerate(seq_no_ts)]
    seq_after_gap = [{**row, "submitted_at": (base_ts + timedelta(hours=idx)).isoformat()} for idx, row in enumerate(seq_no_ts[:-1])] + [
        {**seq_no_ts[-1], "submitted_at": (base_ts + timedelta(days=45)).isoformat()}
    ]

    theta_no_ts = question_ability_elo_model.replay_abilities(seq_no_ts, diff)[("reading", "tfng")]["theta"]
    theta_same_day = question_ability_elo_model.replay_abilities(seq_same_day, diff)[("reading", "tfng")]["theta"]
    theta_after_gap = question_ability_elo_model.replay_abilities(seq_after_gap, diff)[("reading", "tfng")]["theta"]
    assert abs(theta_no_ts - theta_same_day) < 1e-12
    assert theta_after_gap > theta_same_day


def test_rt_bug_06_user_attempts_sorted_by_submitted_then_started_and_recent_metadata(monkeypatch):
    rows = [
        {
            "id": "newer-start",
            "test_id": "t2",
            "skill": "listening",
            "mode": "practice",
            "status": "scored",
            "raw_score": 10,
            "question_count": 13,
            "started_at": "2026-11-30T10:00:00+00:00",
            "submitted_at": "2026-11-30T10:20:00+00:00",
            "tests": {"id": "t2", "title": "Listening P1"},
        },
        {
            "id": "resumed-old-draft",
            "test_id": "t1",
            "skill": "reading",
            "mode": "mock",
            "status": "scored",
            "raw_score": 38,
            "question_count": 40,
            "started_at": "2026-11-02T09:00:00+00:00",
            "submitted_at": "2026-12-01T20:45:00+00:00",
            "tests": {"id": "t1", "title": "Reading Test 7"},
        },
    ]
    results = [
        {"attempt_id": "newer-start", "band": None, "preliminary_band": None},
        {"attempt_id": "resumed-old-draft", "band": 8.5, "preliminary_band": None},
    ]
    monkeypatch.setattr(learning_profile_readers, "db", lambda: _fake_db({"attempts": rows, "attempt_results": results}))
    ordered = learning_profile_readers.user_attempts("u1")
    assert [a["id"] for a in ordered] == ["resumed-old-draft", "newer-start"]

    monkeypatch.setattr(overview_aggregator, "get_from_cache", lambda k: None)
    monkeypatch.setattr(overview_aggregator, "set_to_cache", lambda *a, **kw: None)
    monkeypatch.setattr(overview_aggregator, "get_user_attempts", lambda uid: ordered)
    monkeypatch.setattr(overview_aggregator, "get_learner_goal", lambda uid: _goal())
    monkeypatch.setattr(
        overview_aggregator,
        "compute_current_bands",
        lambda uid, atts: {
            "current_bands": {
                "listening": {"band": None, "source": "insufficient", "attempts_used": 0, "low_confidence": True},
                "reading": {"band": 8.5, "source": "mock", "attempts_used": 1, "low_confidence": True},
                "writing": {"band": None, "source": "insufficient", "attempts_used": 0, "low_confidence": True},
                "speaking": {"band": None, "source": "insufficient", "attempts_used": 0, "low_confidence": True},
                "overall": None,
            },
            "exam": {"test_date": None, "days_remaining": None, "exam_soon": False},
            "goal_set": True,
        },
    )
    monkeypatch.setattr(overview_aggregator, "resolve_effective_baseline", lambda uid, g, *a, **kw: g)
    monkeypatch.setattr(overview_aggregator, "compute_placement_eligibility", lambda uid, g: (True, None, None))
    monkeypatch.setattr(
        overview_aggregator,
        "load_attempt_quality_map",
        lambda uid, atts: {a["id"]: {"answered_non_empty": 10, "word_count": 0} for a in atts},
    )
    monkeypatch.setattr(overview_aggregator, "compute_daily_active_minutes", lambda *a, **kw: {})
    monkeypatch.setattr(overview_aggregator, "get_gamification_state", lambda uid: {})
    monkeypatch.setattr(overview_aggregator, "sync_new_badge_notifications", lambda *a, **kw: None)
    monkeypatch.setattr(overview_aggregator, "resolve_equipped_badge", lambda *a, **kw: None)
    monkeypatch.setattr(
        overview_aggregator,
        "compute_personalized_roadmap",
        lambda *a, **kw: {"skill_diagnostics": {}, "weak_types": [], "predicted_overall": 0.0, "study_milestones": [], "roadmap": {}},
    )
    monkeypatch.setattr(
        overview_aggregator,
        "compute_monthly_progression",
        lambda *a, **kw: {"monthly_progression": [], "monthly_scorecard": {}},
    )
    monkeypatch.setattr(overview_aggregator, "compute_question_type_accuracy", lambda *a, **kw: {"report": []})
    monkeypatch.setattr(overview_aggregator, "get_user_answers_cached", lambda *a, **kw: [])
    monkeypatch.setattr(overview_aggregator, "compute_learner_badges", lambda *a, **kw: {"summary": {}, "badges": []})
    ov = overview_aggregator.compute_learning_profile_overview("u1")
    first, second = ov["recent_submissions"][0], ov["recent_submissions"][1]
    assert first["id"] == "resumed-old-draft"
    assert first["skill"] == "reading" and first["mode"] == "mock"
    assert first["raw_score"] == 38 and first["total_questions"] == 40
    assert second["skill"] == "listening" and second["raw_score"] == 10 and second["total_questions"] == 13


def test_fix_13_difficulties_uses_rpc_and_falls_back(monkeypatch):
    journey_data_readers._difficulty_cache.clear()
    rpc_calls = []

    class _FakeRpcDb:
        def rpc(self, name, params):
            rpc_calls.append((name, list(params["p_question_ids"])))
            return SimpleNamespace(
                execute=lambda: SimpleNamespace(
                    data=[{"question_id": "q1", "correct_count": 7, "total_count": 10}]
                )
            )

    monkeypatch.setattr(journey_data_readers, "db", lambda: _FakeRpcDb())
    res = journey_data_readers.difficulties({"q1", "q2"})
    assert rpc_calls and rpc_calls[0][0] == "get_question_difficulty_stats"
    assert set(res) == {"q1", "q2"}
    assert res["q1"] == question_ability_elo_model.question_difficulty(7, 10)
    assert res["q2"] == question_ability_elo_model.question_difficulty(0, 0)

    # Nếu RPC lỗi -> fallback tự động về _paged không gãy request
    journey_data_readers._difficulty_cache.clear()
    journey_data_readers._difficulty_rpc_warned = False

    class _FailingRpcDb:
        def rpc(self, name, params):
            raise RuntimeError("rpc missing")

        def table(self, name):
            return _FakeTableQuery([
                {"question_id": "q1", "is_correct": True},
                {"question_id": "q1", "is_correct": False},
            ])

    monkeypatch.setattr(journey_data_readers, "db", lambda: _FailingRpcDb())
    fallback = journey_data_readers.difficulties({"q1"})
    assert fallback["q1"] == question_ability_elo_model.question_difficulty(1, 2)


def test_fix_14_difficulties_singleflight_deduplicates_concurrent_calls(monkeypatch):
    import threading
    import time as _time

    journey_data_readers._difficulty_cache.clear()
    rpc_count = 0

    class _SlowRpcDb:
        def rpc(self, name, params):
            nonlocal rpc_count
            rpc_count += 1
            _time.sleep(0.05)
            return SimpleNamespace(
                execute=lambda: SimpleNamespace(
                    data=[{"question_id": "q-sync", "correct_count": 3, "total_count": 4}]
                )
            )

    monkeypatch.setattr(journey_data_readers, "db", lambda: _SlowRpcDb())
    results = []
    threads = [
        threading.Thread(target=lambda: results.append(journey_data_readers.difficulties({"q-sync"})))
        for _ in range(4)
    ]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    assert len(results) == 4
    assert rpc_count == 1
    assert all(r["q-sync"] == question_ability_elo_model.question_difficulty(3, 4) for r in results)


def test_goal_reached_badge_cases_c1_to_c6():
    cfg = {
        "streak_tiers": {"bronze": 3, "silver": 14, "gold": 30},
        "mastery_gold_accuracy_pct": 80, "mastery_gold_min_types": 3, "mastery_gold_min_scored": 20,
        "breakthrough_bronze_delta": 0.5, "breakthrough_silver_band": 6.5,
    }
    streak = {"current_streak": 1, "longest_streak": 1}

    def _run(skills_bands: list[tuple[str, float]], inp: float, src: str, target: float, pred: float):
        atts = [
            {"id": f"a-{i}", "skill": sk, "status": "scored", "band": b, "answered_non_empty": 20, "word_count": 200}
            for i, (sk, b) in enumerate(skills_bands)
        ]
        goal = {"input_band": inp, "baseline_source": src, "target_overall": target}
        res = learner_badges_service.compute_learner_badges(atts, streak, goal, predicted_band=pred, cfg=cfg)
        return next(b for b in res["badges"] if b["id"] == "breakthrough_gold")

    # C1: 1 bài Reading 4.5, mục tiêu 4.0 -> Khoá
    c1 = _run([("reading", 4.5)], 4.5, "auto_first_valid", 4.0, 4.5)
    assert c1["unlocked"] is False
    assert "4 kỹ năng" in c1["description"]
    assert c1["current_value"] == 1 and c1["target_value"] == 4

    # C2: 4 kỹ năng 6.0, đầu vào 6.0, hạ mục tiêu xuống 4.0 -> Khoá
    four_60 = [("listening", 6.0), ("reading", 6.0), ("writing", 6.0), ("speaking", 6.0)]
    c2 = _run(four_60, 6.0, "placement_test", 4.0, 6.0)
    assert c2["unlocked"] is False
    assert "0.5" in c2["description"]

    # C3: 4 kỹ năng 6.5, đầu vào 5.0, mục tiêu 6.5 -> Mở
    four_65 = [("listening", 6.5), ("reading", 6.5), ("writing", 6.5), ("speaking", 6.5)]
    c3 = _run(four_65, 5.0, "placement_test", 6.5, 6.5)
    assert c3["unlocked"] is True

    # C4: 4 kỹ năng 6.5, đầu vào tự khai 5.0, mục tiêu 6.5 -> Khoá
    c4 = _run(four_65, 5.0, "legacy_self_reported", 6.5, 6.5)
    assert c4["unlocked"] is False
    assert "đầu vào" in c4["description"]

    # C5: 3 kỹ năng có band, dự báo chạm mục tiêu 6.0 -> Khoá
    three_60 = [("listening", 6.0), ("reading", 6.0), ("writing", 6.0)]
    c5 = _run(three_60, 5.0, "placement_test", 6.0, 6.0)
    assert c5["unlocked"] is False
    assert c5["current_value"] == 3 and c5["target_value"] == 4

    # C6: 4 kỹ năng 6.0, mục tiêu 6.5 -> Khoá
    c6 = _run(four_60, 5.0, "placement_test", 6.5, 6.0)
    assert c6["unlocked"] is False
    assert c6["current_value"] == 6.0 and c6["target_value"] == 6.5
