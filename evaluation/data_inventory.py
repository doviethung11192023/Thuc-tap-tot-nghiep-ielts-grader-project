"""Data inventory: how much real data exists for each evaluation tier (counts only, no personal data)."""
import json

from db_readonly_connection import query

SQL = {
    "profiles_by_role": "SELECT role::text, count(*) n FROM profiles GROUP BY 1 ORDER BY 1",
    "learners": "SELECT count(*) n FROM learner_profiles",
    "learners_with_goal": "SELECT count(*) n FROM learner_profiles WHERE target_overall IS NOT NULL",
    "baseline_sources": "SELECT baseline_source, count(*) n FROM learner_profiles GROUP BY 1",
    "attempts_by_skill_mode_status": """
        SELECT skill::text, mode::text, status::text, count(*) n, count(DISTINCT learner_id) users
        FROM attempts GROUP BY 1,2,3 ORDER BY 1,2,3""",
    "attempt_month_range": """
        SELECT min(submitted_at) first_submit, max(submitted_at) last_submit FROM attempts WHERE submitted_at IS NOT NULL""",
    "lr_answers_scored": """
        SELECT a.skill::text, count(*) answers, count(DISTINCT a.learner_id) users, count(DISTINCT x.question_id) questions,
               avg((x.is_correct)::int)::numeric(4,3) p_correct
        FROM answers x JOIN attempts a ON a.id = x.attempt_id
        WHERE a.skill IN ('listening','reading') AND a.status = 'scored' AND x.is_correct IS NOT NULL
        GROUP BY 1""",
    "lr_users_ge2_attempts": """
        SELECT count(*) n FROM (SELECT learner_id FROM attempts WHERE skill IN ('listening','reading')
        AND status='scored' GROUP BY 1 HAVING count(*) >= 2) t""",
    "lr_answers_per_user_quantiles": """
        SELECT percentile_cont(ARRAY[0.25,0.5,0.75,0.9]) WITHIN GROUP (ORDER BY n) q FROM (
          SELECT a.learner_id, count(*) n FROM answers x JOIN attempts a ON a.id=x.attempt_id
          WHERE a.skill IN ('listening','reading') AND a.status='scored' AND x.is_correct IS NOT NULL GROUP BY 1) t""",
    "banded_attempt_pairs": """
        SELECT skill::text, mode::text, count(*) learners_ge2 FROM (
          SELECT learner_id, skill, mode FROM attempt_results WHERE band IS NOT NULL AND band > 0
          GROUP BY 1,2,3 HAVING count(*) >= 2) t GROUP BY 1,2 ORDER BY 1,2""",
    "placement_sessions": "SELECT status, count(*) n FROM placement_sessions GROUP BY 1",
    "published_tests": """
        SELECT skill::text, allowed_mode::text, count(*) n FROM tests WHERE status='published' GROUP BY 1,2 ORDER BY 1,2""",
    "question_types": """
        SELECT g.question_type::text, count(*) n FROM questions q JOIN question_groups g ON g.id = q.group_id GROUP BY 1""",
}


def main() -> None:
    out = {}
    for name, sql in SQL.items():
        try:
            out[name] = query(sql)
        except Exception as exc:  # report and continue: schema names may differ
            out[name] = f"ERROR: {type(exc).__name__}: {str(exc).splitlines()[0]}"
    print(json.dumps(out, default=str, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
