"""Read-only catalog & item-difficulty loader for offline vignette evaluation.

Queries only published tests and graded answer counts from Postgres via
db_readonly_connection, outputting both Engine A (catalog_a) and Engine B (tests_b)
schemas without touching production write paths or caches.
"""
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any, Optional

EVAL_DIR = Path(__file__).resolve().parent
BACKEND_DIR = EVAL_DIR.parent / "backend"
if str(EVAL_DIR) not in sys.path:
    sys.path.insert(0, str(EVAL_DIR))
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.services.learner_journey.question_ability_elo_model import question_difficulty  # noqa: E402
from db_readonly_connection import query  # noqa: E402

EXPECTED_COUNTS = {
    ("listening", "practice"): 5,
    ("listening", "mock"): 5,
    ("reading", "practice"): 4,
    ("reading", "mock"): 5,
    ("writing", "practice"): 22,
    ("writing", "mock"): 5,
    ("speaking", "practice"): 21,
    ("speaking", "mock"): 5,
}

SQL_TESTS = """
SELECT id::text AS id, title, skill::text AS skill, duration_minutes,
       coalesce(difficulty::text, 'medium') AS difficulty, coalesce(source_name, '') AS source_name,
       coalesce(allowed_mode::text, 'both') AS allowed_mode, coalesce(is_placement, false) AS is_placement,
       created_at::text AS created_at
FROM tests WHERE status = 'published' ORDER BY created_at, id
"""

SQL_SECTIONS = """
SELECT s.id::text AS id, s.test_id::text AS test_id, s.order_no, s.kind::text AS kind,
       wt.task_type::text AS task_type, wt.prompt_category
FROM sections s
JOIN tests t ON t.id = s.test_id
LEFT JOIN writing_tasks wt ON wt.section_id = s.id
WHERE t.status = 'published' ORDER BY s.test_id, s.order_no
"""

SQL_QUESTIONS = """
SELECT q.id::text AS question_id, q.number AS question_number,
       g.lr_section_id::text AS section_id, g.question_type::text AS question_type
FROM questions q
JOIN question_groups g ON g.id = q.group_id
JOIN sections s ON s.id = g.lr_section_id
JOIN tests t ON t.id = s.test_id
WHERE t.status = 'published' ORDER BY g.lr_section_id, q.number, q.id
"""

SQL_DIFFICULTY_STATS = """
SELECT question_id::text AS question_id,
       count(*) FILTER (WHERE is_correct IS TRUE) AS correct_count,
       count(*) AS total_count
FROM answers WHERE is_correct IS NOT NULL GROUP BY question_id
"""


def _mean_or_none(vals: list[float]) -> Optional[float]:
    return round(sum(vals) / len(vals), 4) if vals else None


def load_vignette_catalog() -> dict[str, Any]:
    """Load published tests in Engine A & B shapes, Elo item difficulties, and empirical p_correct."""
    test_rows = query(SQL_TESTS)
    sec_rows = query(SQL_SECTIONS)
    q_rows = query(SQL_QUESTIONS)
    stat_rows = query(SQL_DIFFICULTY_STATS)

    q_rates: dict[str, float] = {}
    difficulty_map: dict[str, float] = {}
    for r in stat_rows:
        c, n = int(r["correct_count"] or 0), int(r["total_count"] or 0)
        qid = r["question_id"]
        difficulty_map[qid] = question_difficulty(c, n)
        if n > 0:
            q_rates[qid] = c / n

    q_by_sec: dict[str, list[tuple[str, str]]] = defaultdict(list)
    for r in q_rows:
        q_by_sec[r["section_id"]].append((r["question_id"], r["question_type"] or "other"))

    secs_by_test: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for r in sec_rows:
        secs_by_test[r["test_id"]].append(r)

    catalog_a: list[dict[str, Any]] = []
    tests_b: list[dict[str, Any]] = []
    empirical_p_test: dict[str, Optional[float]] = {}
    empirical_p_part: dict[tuple[str, int], Optional[float]] = {}
    actual_counts: dict[tuple[str, str], int] = defaultdict(int)

    for t in test_rows:
        tid = t["id"]
        actual_counts[(t["skill"], t["allowed_mode"])] += 1
        secs_a = []
        qtypes_set: set[str] = set()
        qtype_counts: dict[str, int] = {}
        total_q = 0
        task_types: set[str] = set()
        test_q_rates: list[float] = []

        for s in sorted(secs_by_test.get(tid, []), key=lambda x: x["order_no"]):
            qs = q_by_sec.get(s["id"], [])
            secs_a.append({
                "order_no": s["order_no"],
                "task_type": s["task_type"],
                "prompt_category": s["prompt_category"],
                "questions": qs,
            })
            if s["task_type"]:
                task_types.add(s["task_type"])
            part_rates = [q_rates[qid] for qid, _ in qs if qid in q_rates]
            empirical_p_part[(tid, s["order_no"])] = _mean_or_none(part_rates)
            test_q_rates.extend(part_rates)
            for _, qt in qs:
                qtypes_set.add(qt)
                qtype_counts[qt] = qtype_counts.get(qt, 0) + 1
                total_q += 1

        empirical_p_test[tid] = _mean_or_none(test_q_rates)
        catalog_a.append({
            "id": tid,
            "title": t["title"],
            "skill": t["skill"],
            "allowed_mode": t["allowed_mode"],
            "created_at": t["created_at"],
            "sections": secs_a,
        })
        tests_b.append({
            "id": tid,
            "title": t["title"],
            "skill": t["skill"],
            "duration_min": t["duration_minutes"],
            "difficulty": t["difficulty"] or "medium",
            "source_name": t["source_name"] or "",
            "allowed_mode": t["allowed_mode"] or "both",
            "is_placement": bool(t["is_placement"]),
            "question_types": sorted(qtypes_set),
            "question_type_counts": qtype_counts,
            "total_questions": total_q,
            "task_types": sorted(task_types),
        })

    count_mismatches = [
        {"skill": k[0], "allowed_mode": k[1], "expected": v, "actual": actual_counts.get(k, 0)}
        for k, v in sorted(EXPECTED_COUNTS.items()) if actual_counts.get(k, 0) != v
    ]
    return {
        "catalog_a": catalog_a,
        "tests_b": tests_b,
        "difficulty_map": difficulty_map,
        "empirical_p_test": empirical_p_test,
        "empirical_p_part": empirical_p_part,
        "actual_counts": {f"{k[0]}:{k[1]}": v for k, v in sorted(actual_counts.items())},
        "count_mismatches": count_mismatches,
    }
