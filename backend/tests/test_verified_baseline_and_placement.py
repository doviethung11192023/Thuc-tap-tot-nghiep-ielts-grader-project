"""12-Case Regression & Security Suite for Verified Baseline, Quick Placement & 3-Screen Admin Control (BL-01..BL-12)."""
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.endpoints.admin.content import core as admin_core_ep
from app.api.endpoints.admin.content import tests as admin_tests_ep
from app.api.endpoints.admin import users_reviews_statistics as admin_users_ep
from app.api.endpoints.student_practice import analytics as analytics_ep
from app.api.endpoints.student_practice import placement as placement_ep
from app.core.domain_errors import DomainError
from app.core.security import User, get_current_user, require_admin
from app.main import domain_error_handler
from app.services.admin import learner_baseline_admin, system_settings_service, test_difficulty_calibrator
from app.services.cms import cms_tests
from app.services.learning_profile import (
    baseline_service,
    common,
    gamification_config,
    learner_badges_service,
    placement_service,
    rasch_calibration,
)
from app.services.practice import learner_profile_store


class _MemQuery:
    def __init__(self, tables: dict[str, list[dict]], name: str):
        self._tables = tables
        self._name = name
        self._filters: list = []
        self._op = "select"
        self._payload = None
        self._limit: int | None = None

    def select(self, *a, **kw): return self
    def eq(self, col, val): self._filters.append(lambda r: r.get(col) == val); return self
    def neq(self, col, val): self._filters.append(lambda r: r.get(col) != val); return self
    def in_(self, col, vals): s = set(vals); self._filters.append(lambda r: r.get(col) in s); return self
    def lte(self, col, val): self._filters.append(lambda r: (r.get(col) or 0) <= val); return self
    def gte(self, col, val): self._filters.append(lambda r: (r.get(col) or 0) >= val); return self
    def order(self, *a, **kw): return self
    def limit(self, n): self._limit = n; return self
    def insert(self, payload): self._op = "insert"; self._payload = payload; return self
    def update(self, payload): self._op = "update"; self._payload = payload; return self
    def upsert(self, payload): self._op = "upsert"; self._payload = payload; return self

    def execute(self):
        rows = self._tables.setdefault(self._name, [])
        if self._op == "insert":
            rec = {"id": self._payload.get("id", f"{self._name}-{len(rows)+1}"), **self._payload}
            rows.append(rec)
            return SimpleNamespace(data=[rec])
        if self._op == "upsert":
            rec = dict(self._payload)
            rows[:] = [r for r in rows if r.get("key") != rec.get("key")]
            rows.append(rec)
            return SimpleNamespace(data=[rec])
        matched = [r for r in rows if all(fn(r) for fn in self._filters)]
        if self._op == "update":
            updated = []
            for r in matched:
                r.update(self._payload)
                updated.append(dict(r))
            return SimpleNamespace(data=updated)
        if self._limit is not None:
            matched = matched[: self._limit]
        return SimpleNamespace(data=[dict(r) for r in matched], count=len(matched))


def _mem_db(tables: dict[str, list[dict]]):
    return SimpleNamespace(table=lambda name: _MemQuery(tables, name))


def _app_client(router, role="learner", user_id="u-bl-1"):
    app = FastAPI()
    app.add_exception_handler(DomainError, domain_error_handler)
    u = User(id=user_id, role=role, is_active=True)
    app.dependency_overrides[get_current_user] = lambda: u
    app.dependency_overrides[require_admin] = lambda: u
    app.include_router(router)
    return TestClient(app)


def test_bl01_student_goals_ignores_input_band_and_allows_any_target(monkeypatch):
    captured: list[dict] = []
    tables = {"learner_profiles": [{"user_id": "u-bl-1", "input_band": 7.5, "baseline_source": "legacy_self_reported"}]}
    orig_db = _mem_db(tables)

    def _spy_db():
        return SimpleNamespace(
            table=lambda n: SimpleNamespace(
                select=lambda *a: orig_db.table(n).select(*a),
                update=lambda p: (captured.append(p), orig_db.table(n).update(p))[1],
            )
        )

    monkeypatch.setattr(learner_profile_store, "db", _spy_db)
    client = _app_client(analytics_ep.router)
    res = client.put("/learning-profile/goals", json={"input_band": 1.0, "target_overall": 6.0})
    assert res.status_code == 200
    assert captured and "input_band" not in captured[0]
    assert captured[0]["target_overall"] == 6.0
    assert tables["learner_profiles"][0]["input_band"] == 7.5


def test_bl02_and_bl03_breakthrough_bronze_anti_hack_and_verified():
    cfg = dict(gamification_config.DEFAULT_LEARNER_GAMIFICATION_CONFIG)
    attempts = [{"id": "a1", "skill": "reading", "status": "scored", "band": 6.0}]
    streak = {"current_streak": 1, "longest_streak": 1}

    # BL-02: legacy_self_reported cannot hack breakthrough_bronze even with +5.0 gap
    unverified_goal = {"input_band": 1.0, "baseline_source": "legacy_self_reported", "target_overall": 7.0}
    b_hack = learner_badges_service.compute_learner_badges(attempts, streak, unverified_goal, predicted_band=6.0, cfg=cfg)
    assert next(b for b in b_hack["badges"] if b["id"] == "breakthrough_bronze")["unlocked"] is False

    # BL-03: placement_test verified baseline with +0.5 delta unlocks breakthrough_bronze
    verified_goal = {"input_band": 5.0, "baseline_source": "placement_test", "target_overall": 7.0}
    b_ok = learner_badges_service.compute_learner_badges(attempts, streak, verified_goal, predicted_band=5.5, cfg=cfg)
    assert next(b for b in b_ok["badges"] if b["id"] == "breakthrough_bronze")["unlocked"] is True


def test_bl04_auto_lock_first_valid_attempt(monkeypatch):
    common.clear_all_profile_cache()
    tables = {"learner_profiles": [{"user_id": "u-auto", "input_band": None, "baseline_source": "unmeasured"}]}
    monkeypatch.setattr(baseline_service, "db", lambda: _mem_db(tables))
    monkeypatch.setattr(baseline_service, "get_placement_config_cached", lambda: dict(baseline_service.DEFAULT_PLACEMENT_CONFIG))
    atts = [{"id": "a1", "skill": "reading", "status": "scored", "band": 6.0, "submitted_at": "2026-11-30T10:00:00Z"}]
    qmap = {"a1": {"answered_non_empty": 24, "word_count": 0}}
    goal = {"input_band": None, "baseline_source": "unmeasured", "target_overall": 7.0}
    out = baseline_service.resolve_effective_baseline("u-auto", goal, atts, {"overall": None}, qmap)
    assert out["baseline_source"] == "auto_first_valid"
    assert out["input_band"] == 6.0
    assert tables["learner_profiles"][0]["baseline_source"] == "auto_first_valid"


def _sample_lr_test(skill: str, tid: str, sec_id: str, q_prefix: str):
    return {
        "id": tid,
        "title": f"Sample {skill}",
        "skill": skill,
        "sections": [
            {
                "id": sec_id,
                "order_no": 1,
                "title": "Part 1",
                "lr_sections": [
                    {
                        "passage": "Reading passage content" if skill == "reading" else "Transcript secret",
                        "audio_key": "https://cdn.example.com/audio.mp3" if skill == "listening" else None,
                        "transcript": "Secret transcript",
                        "question_groups": [
                            {
                                "id": f"g-{q_prefix}",
                                "order_no": 1,
                                "question_type": "completion",
                                "subtype": "summary_completion",
                                "instructions": "Answer questions",
                                "questions": [{"id": f"{q_prefix}{i}", "number": i, "prompt": f"Q{i}", "question_options": []} for i in range(1, 6)],
                                "group_options": [],
                            }
                        ],
                    }
                ],
            }
        ],
    }


def test_bl05_06_07_08_placement_start_guard_rasch_grade_and_cooldown(monkeypatch):
    common.clear_all_profile_cache()
    l_test = _sample_lr_test("listening", "t-l1", "s-l1", "ql")
    r_test = _sample_lr_test("reading", "t-r1", "s-r1", "qr")
    tables = {
        "tests": [
            {"id": "t-l1", "title": "L1", "skill": "listening", "status": "published", "allowed_mode": "practice", "is_placement": True},
            {"id": "t-r1", "title": "R1", "skill": "reading", "status": "published", "allowed_mode": "practice", "is_placement": True},
        ],
        "placement_sessions": [],
        "learner_profiles": [{"user_id": "u-p1", "input_band": None, "baseline_source": "unmeasured"}],
    }
    fake = _mem_db(tables)
    monkeypatch.setattr(placement_service, "db", lambda: fake)
    monkeypatch.setattr(baseline_service, "db", lambda: fake)
    monkeypatch.setattr(placement_service, "get_placement_config_cached", lambda: dict(baseline_service.DEFAULT_PLACEMENT_CONFIG))
    monkeypatch.setattr(placement_service, "get_learner_goal", lambda uid: {
        "input_band": tables["learner_profiles"][0]["input_band"],
        "baseline_source": tables["learner_profiles"][0]["baseline_source"],
    })
    monkeypatch.setattr(placement_service, "load_lr_test", lambda tid: l_test if tid == "t-l1" else r_test)
    monkeypatch.setattr(placement_service, "load_lr_question_keys", lambda qids: {qid: {"accepted_answers": ["apple"]} for qid in qids})
    monkeypatch.setattr(placement_service, "lookup_band", lambda sk, raw40: 7.0 if raw40 >= 32 else 4.5)
    monkeypatch.setattr(placement_service, "compute_section_irt_delta", lambda qids, min_responses=3: (1.0, 0.35, len(qids)))

    client = _app_client(placement_ep.router, user_id="u-p1")
    # BL-05: Start returns stripped content (no question_answer_keys, no explanation, no transcript/listening passage)
    start_res = client.post("/placement/start")
    assert start_res.status_code == 200
    data = start_res.json()["data"]
    sid = data["session_id"]
    assert data["listening_section"]["passage_text"] is None
    assert "transcript" not in data["listening_section"]
    assert "question_answer_keys" not in str(data)

    # BL-06: Min answered ratio (< 5/10) -> 400
    bad_sub = client.post(f"/placement/{sid}/submit", json={"listening_answers": {"ql1": "apple"}, "reading_answers": {}})
    assert bad_sub.status_code == 400

    # BL-07: Valid submission -> Rasch delta applied, locks baseline_source='placement_test', double submit idempotent
    all_l = {f"ql{i}": "apple" for i in range(1, 6)}
    all_r = {f"qr{i}": "apple" for i in range(1, 6)}
    ok_sub = client.post(f"/placement/{sid}/submit", json={"listening_answers": all_l, "reading_answers": all_r, "time_spent_sec": 300})
    assert ok_sub.status_code == 200
    sub_data = ok_sub.json()["data"]
    assert sub_data["listening_band"] == 7.5  # 7.0 + 0.35 = 7.35 -> round_to_ielts_band -> 7.5
    assert sub_data["overall_band"] == 7.5
    assert tables["learner_profiles"][0]["baseline_source"] == "placement_test"

    dup_sub = client.post(f"/placement/{sid}/submit", json={"listening_answers": {}, "reading_answers": {}})
    assert dup_sub.status_code == 200 and dup_sub.json()["data"]["overall_band"] == 7.5

    # BL-08: Cooldown rejects immediate retake
    re_start = client.post("/placement/start")
    assert re_start.status_code == 400


def test_bl09_and_bl10_admin_settings_and_test_metadata(monkeypatch):
    tables = {
        "system_settings": [{"key": "placement_config", "value": dict(baseline_service.DEFAULT_PLACEMENT_CONFIG)}],
        "tests": [{"id": "t1", "title": "Listening Test 6", "skill": "listening", "status": "published", "difficulty": "medium", "is_placement": False, "allowed_mode": "practice", "source_type": "original", "created_at": "2026-11-01T00:00:00Z"}],
    }
    fake = _mem_db(tables)
    monkeypatch.setattr(system_settings_service, "db", lambda: fake)
    monkeypatch.setattr(system_settings_service, "write_audit", lambda *a, **kw: None)
    monkeypatch.setattr(cms_tests, "db", lambda: fake)
    audits = []
    monkeypatch.setattr(cms_tests, "write_audit", lambda *a, **kw: audits.append(a[1]))

    core_client = _app_client(admin_core_ep.router, role="admin", user_id="adm-1")
    assert core_client.put("/core/settings/placement_config", json={"value": {"retake_cooldown_days": 0}}).status_code == 400
    ok_set = core_client.put("/core/settings/placement_config", json={"value": {"duration_minutes": 15, "min_answered_ratio": 0.6}})
    assert ok_set.status_code == 200

    t_client = _app_client(admin_tests_ep.router, role="admin", user_id="adm-1")
    patch_res = t_client.patch("/tests/t1/metadata", json={"difficulty": "hard", "is_placement": True})
    assert patch_res.status_code == 200
    assert patch_res.json()["data"]["difficulty"] == "hard"
    assert patch_res.json()["data"]["is_placement"] is True
    assert "update_test_metadata" in audits


def test_bl11_difficulty_calibrator_rasch_and_empirical(monkeypatch):
    tables = {
        "tests": [
            {"id": "t-r", "title": "Hard Reading", "skill": "reading", "status": "published", "difficulty": "medium", "is_placement": False, "allowed_mode": "practice"},
            {"id": "t-w", "title": "Easy Writing", "skill": "writing", "status": "published", "difficulty": "medium", "is_placement": False, "allowed_mode": "practice"},
        ],
        "sections": [{"id": "s1", "test_id": "t-r", "kind": "lr"}],
        "question_groups": [{"lr_section_id": "s1", "questions": [{"id": "q1"}, {"id": "q2"}, {"id": "q3"}]}],
        # Low accuracy (0/4 per question) -> high positive Rasch b_q -> hard!
        "answers": [{"question_id": qid, "is_correct": False} for qid in ("q1", "q2", "q3") for _ in range(4)],
        "attempt_results": [{"test_id": "t-w", "status": "scored", "band": 7.0} for _ in range(3)],
    }
    fake = _mem_db(tables)
    monkeypatch.setattr(test_difficulty_calibrator, "db", lambda: fake)
    monkeypatch.setattr(rasch_calibration, "db", lambda: fake)
    monkeypatch.setattr(test_difficulty_calibrator, "write_audit", lambda *a, **kw: None)

    t_client = _app_client(admin_tests_ep.router, role="admin", user_id="adm-1")
    sug = t_client.get("/tests/difficulty-suggestions")
    assert sug.status_code == 200
    items = {i["id"]: i for i in sug.json()["data"]["items"]}
    assert items["t-r"]["signal_source"] == "rasch_irt" and items["t-r"]["suggested_difficulty"] == "hard"
    assert items["t-w"]["signal_source"] == "attempt_band_empirical" and items["t-w"]["suggested_difficulty"] == "easy"

    ap = t_client.post("/tests/difficulty-apply", json={"updates": [{"test_id": "t-r", "difficulty": "hard"}, {"test_id": "t-w", "difficulty": "easy"}]})
    assert ap.status_code == 200 and ap.json()["data"]["updated_count"] == 2
    assert tables["tests"][0]["difficulty"] == "hard" and tables["tests"][1]["difficulty"] == "easy"


def test_bl12_admin_calibrate_learner_baseline_audit(monkeypatch):
    tables = {"learner_profiles": [{"user_id": "u-target", "input_band": 5.5, "baseline_source": "legacy_self_reported"}]}
    fake = _mem_db(tables)
    monkeypatch.setattr(learner_baseline_admin, "db", lambda: fake)
    audits = []
    monkeypatch.setattr(learner_baseline_admin, "write_audit", lambda *a, **kw: audits.append((a[1], kw.get("after"))))
    monkeypatch.setattr(learner_baseline_admin, "get_user_attempts", lambda uid: [{"id": "a1", "skill": "reading", "status": "scored", "band": 6.5}])
    monkeypatch.setattr(learner_baseline_admin, "load_attempt_quality_map", lambda uid, a: {"a1": {"answered_non_empty": 25, "word_count": 0}})
    monkeypatch.setattr(learner_baseline_admin, "compute_current_bands", lambda uid, atts: {
        "current_bands": {"reading": {"band": 6.5}, "listening": {"band": None}, "writing": {"band": None}, "speaking": {"band": None}, "overall": None}
    })

    client = _app_client(admin_users_ep.router, role="admin", user_id="adm-1")
    # Short reason -> 422 Pydantic validation
    assert client.put("/learners/u-target/baseline", json={"mode": "sync_br12", "reason": "ok"}).status_code == 422

    # sync_br12
    r1 = client.put("/learners/u-target/baseline", json={"mode": "sync_br12", "reason": "Chuan hoa tu du lieu BR-12"})
    assert r1.status_code == 200
    assert tables["learner_profiles"][0]["input_band"] == 6.5
    assert tables["learner_profiles"][0]["baseline_source"] == "admin_verified"

    # reset_unmeasured
    r2 = client.put("/learners/u-target/baseline", json={"mode": "reset_unmeasured", "reason": "Mo lai Placement Test cho hoc vien"})
    assert r2.status_code == 200
    assert tables["learner_profiles"][0]["input_band"] is None
    assert tables["learner_profiles"][0]["baseline_source"] == "unmeasured"
    assert len(audits) == 2


def test_bl13_rasch_calibration_excludes_blank_attempts(monkeypatch):
    # 5 valid attempts get q1..q5 correct; 10 blank 0/40 attempts leave q1..q5 blank -> must NOT pull b_q positive!
    valid_rows = [
        {"attempt_id": f"v{a}", "question_id": f"q{q}", "answer": "ans", "is_correct": True}
        for a in range(5)
        for q in range(1, 6)
    ]
    blank_rows = [
        {"attempt_id": f"b{a}", "question_id": f"q{q}", "answer": "", "is_correct": False}
        for a in range(10)
        for q in range(1, 6)
    ]
    monkeypatch.setattr(rasch_calibration, "db", lambda: _mem_db({"answers": valid_rows + blank_rows}))
    cal = rasch_calibration.compute_question_rasch_b(["q1", "q2", "q3", "q4", "q5"], min_responses=3)
    assert cal["q1"]["n"] == 5 and cal["q1"]["p"] == 1.0
    assert cal["q1"]["b"] < 0

