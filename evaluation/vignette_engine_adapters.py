"""Adapters invoking real production Engine A, Engine B, and B1 linear baseline.

Never copies recommendation logic: Engine A calls build_next_step() directly, and
Engine B calls compute_personalized_roadmap() with DB readers mocked to vignette data.
"""
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from unittest.mock import patch

EVAL_DIR = Path(__file__).resolve().parent
BACKEND_DIR = EVAL_DIR.parent / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

# Prevent backend/app/core/config.py from reading backend/.env or requiring live keys
os.environ.setdefault("SUPABASE_URL", "https://offline-eval.supabase.co")
os.environ.setdefault("SUPABASE_KEY", "offline-eval-anon-key-placeholder")
os.environ.setdefault("SUPABASE_JWT_SECRET", "offline-eval-jwt-secret-min-32-chars")

from app.services.learner_journey.journey_constants import PRACTICE_MODES, SKILL_LABELS, SKILLS  # noqa: E402
from app.services.learner_journey.next_step_rules import JourneyInputs, build_next_step  # noqa: E402
from app.services.learner_journey.suggestion_picker import last_done_by_test  # noqa: E402
from app.services.learning_profile import roadmap_aggregator, roadmap_matcher  # noqa: E402
from app.services.practice.learning_profile_readers import DEFAULT_ROADMAP_CONFIG  # noqa: E402
from vignette_scenario_specs import NOW_ISO  # noqa: E402

NOW = datetime.fromisoformat(NOW_ISO)


class _FixedDatetime(datetime):
    """Freeze datetime.now(tz) to vignette NOW so recency math stays deterministic."""

    @classmethod
    def now(cls, tz=None):
        if tz is not None:
            return NOW.astimezone(tz)
        return NOW.astimezone(timezone.utc).replace(tzinfo=None)


def run_engine_a(scenario: dict[str, Any], catalog_data: dict[str, Any]) -> dict[str, Any]:
    """Call production build_next_step directly without difficulty_loader.

    difficulty_loader is omitted because difficulty_map already holds b_q for every
    published question from DB answers; passing difficulty_map directly yields identical
    output without triggering Supabase reads.
    """
    inputs = JourneyInputs(
        goal=scenario["goal"],
        attempts=scenario["attempts_asc"],
        now=NOW,
        catalog=catalog_data["catalog_a"],
        lr_answers=scenario["lr_answers"],
        difficulty=catalog_data["difficulty_map"],
        criterion_rows=scenario["criterion_rows"],
        writing_task_rows=scenario["writing_task_rows"],
        mock_pool=scenario["mock_pool"],
    )
    return build_next_step(inputs)


def run_engine_b(scenario: dict[str, Any], catalog_data: dict[str, Any]) -> dict[str, Any]:
    """Call production compute_personalized_roadmap with DB caches mocked to scenario rows."""
    lr_by_att = scenario["lr_answers"]
    crit_rows = scenario["criterion_rows"]

    def _mock_answers(_user_id: str, attempt_ids: list[str]) -> list[dict[str, Any]]:
        wanted = set(attempt_ids)
        return [
            {"attempt_id": r["attempt_id"], "question_id": r["question_id"], "is_correct": r["is_correct"],
             "question_type": r["question_type"], "question_subtype": ""}
            for r in lr_by_att if r["attempt_id"] in wanted
        ]

    def _mock_criteria(_user_id: str, attempt_ids: list[str]) -> list[dict[str, Any]]:
        wanted = set(attempt_ids)
        return [
            {"attempt_id": c["attempt_id"], "skill": c["skill"], "code": c["code"], "name": c["code"],
             "band": c["band"], "task_no": c["task_no"], "is_official": True, "date": c["submitted_at"]}
            for c in crit_rows if c["attempt_id"] in wanted
        ]

    with patch.object(roadmap_aggregator, "get_user_answers_cached", side_effect=_mock_answers), \
         patch.object(roadmap_aggregator, "get_user_criteria_cached", side_effect=_mock_criteria), \
         patch.object(roadmap_aggregator, "get_all_published_tests", return_value=catalog_data["tests_b"]), \
         patch.object(roadmap_aggregator, "get_roadmap_config_cached", return_value=dict(DEFAULT_ROADMAP_CONFIG)), \
         patch.object(roadmap_aggregator, "datetime", _FixedDatetime), \
         patch.object(roadmap_matcher, "datetime", _FixedDatetime):
        return roadmap_aggregator.compute_personalized_roadmap(
            user_id=scenario["spec"]["id"],
            attempts=scenario["attempts_desc"],
            goal=scenario["goal"],
            current_bands=scenario["bands"],
        )


def run_b1_default(scenario: dict[str, Any], catalog_data: dict[str, Any]) -> dict[str, Any]:
    """Giáo trình tuyến tính giống nhau cho mọi người, chỉ tiến theo các bài đã làm; đại diện cho khoá học không cá nhân hoá.

    Sắp đề practice (allowed_mode in practice/both) theo (created_at, id) từng kỹ năng,
    ghép xen kẽ L -> R -> W -> S ([L1, R1, W1, S1, L2, ...]), bỏ các đề learner đã từng làm,
    và lấy 3 đề kế tiếp còn lại (không dùng mục tiêu, band, điểm yếu hay ngày thi).
    """
    by_skill = {
        sk: sorted(
            [t for t in catalog_data["catalog_a"] if t["skill"] == sk and t["allowed_mode"] in PRACTICE_MODES],
            key=lambda t: (t.get("created_at") or "", t["id"]),
        )
        for sk in SKILLS
    }
    curriculum: list[dict[str, Any]] = []
    max_len = max((len(v) for v in by_skill.values()), default=0)
    for round_idx in range(max_len):
        for sk in SKILLS:
            if round_idx < len(by_skill[sk]):
                curriculum.append(by_skill[sk][round_idx])
    done_ids = set(last_done_by_test(scenario["attempts_asc"]).keys())
    remaining = [t for t in curriculum if t["id"] not in done_ids][:3]
    picked = [{"test": t, "skill": t["skill"]} for t in remaining]
    skills_str = "/".join(dict.fromkeys(t["skill"] for t in remaining)) or None
    return {"priority_skill": skills_str, "suggestions": picked}


def _lookup_maps(catalog_data: dict[str, Any]) -> tuple[dict, dict]:
    by_id_a = {t["id"]: t for t in catalog_data["catalog_a"]}
    by_id_b = {t["id"]: t for t in catalog_data["tests_b"]}
    return by_id_a, by_id_b


def _item_counts(test_id: str, parts: list[int], catalog_data: dict[str, Any]) -> tuple[dict, int | None, float | None]:
    by_id_a, by_id_b = _lookup_maps(catalog_data)
    if parts:
        ta = by_id_a.get(test_id, {})
        counts: dict[str, int] = {}
        total = 0
        ps = []
        for s in ta.get("sections", []):
            if s["order_no"] in parts:
                for _, qt in s["questions"]:
                    counts[qt] = counts.get(qt, 0) + 1
                    total += 1
                p = catalog_data["empirical_p_part"].get((test_id, s["order_no"]))
                if p is not None:
                    ps.append(p)
        emp = round(sum(ps) / len(ps), 4) if ps else None
        return counts, (total or None), emp
    tb = by_id_b.get(test_id, {})
    counts = dict(tb.get("question_type_counts") or {})
    total = tb.get("total_questions") or None
    emp = catalog_data["empirical_p_test"].get(test_id)
    return counts, total, emp


def normalize_recommendations(method: str, raw: dict[str, Any], catalog_data: dict[str, Any]) -> list[dict[str, Any]]:
    """Strip method-leaking fields and normalize A, B, and B1 outputs into one common schema."""
    if method == "engine_a":
        items = raw.get("suggestions") or []
    elif method == "engine_b":
        items = (raw.get("roadmap") or {}).get("recommended_tests") or []
    else:
        items = raw.get("suggestions") or []

    out: list[dict[str, Any]] = []
    for rank, item in enumerate(items[:3], start=1):
        if method == "engine_a":
            sk = item["skill"]
            if item.get("kind") == "mock":
                out.append({"rank": rank, "kind": "mock_random", "skill": sk, "test_id": None,
                            "test_title": f"Thi thử Mock ngẫu nhiên — {SKILL_LABELS[sk]}",
                            "parts": [], "question_type_counts": {}, "n_questions": None, "empirical_p_correct": None})
                continue
            parts = list(item.get("parts") or [])
            kind = "test_part" if (item.get("kind") == "part" or parts) else "whole_test"
            tid, title = item["test_id"], item["test_title"]
        elif method == "engine_b":
            sk = item["skill"]
            if item.get("action_type") == "random_mock":
                out.append({"rank": rank, "kind": "mock_random", "skill": sk, "test_id": None,
                            "test_title": f"Thi thử Mock ngẫu nhiên — {SKILL_LABELS[sk]}",
                            "parts": [], "question_type_counts": {}, "n_questions": None, "empirical_p_correct": None})
                continue
            tid, title, parts, kind = item["id"], item["title"], [], "whole_test"
        else:
            t = item["test"]
            tid, title, sk, parts, kind = t["id"], t["title"], item["skill"], [], "whole_test"

        counts, n_q, emp_p = _item_counts(tid, parts, catalog_data)
        out.append({"rank": rank, "kind": kind, "skill": sk, "test_id": tid, "test_title": title,
                    "parts": parts, "question_type_counts": counts, "n_questions": n_q, "empirical_p_correct": emp_p})
    return out
