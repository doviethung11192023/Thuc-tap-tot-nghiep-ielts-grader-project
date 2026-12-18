"""Skill-level synthetic attempt and answer builders for vignette scenarios.

Generates deterministic L/R answer streams (with question-type rates, trends,
question-count caps, and item-difficulty bias) and W/S criterion/task rows using real
published tests from catalog_a.
"""
import random
import sys
from datetime import datetime, timedelta
from pathlib import Path

EVAL_DIR = Path(__file__).resolve().parent
BACKEND_DIR = EVAL_DIR.parent / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.services.learner_journey.journey_constants import (  # noqa: E402
    MOCK_BAND_ATTEMPTS, PRACTICE_BAND_ATTEMPTS, SPEAKING_CRITERIA, WRITING_CRITERIA,
)
from vignette_scenario_specs import NOW_ISO  # noqa: E402

NOW = datetime.fromisoformat(NOW_ISO)


def spread_timestamps(n: int, rng: random.Random, all_recent: bool = False) -> list[datetime]:
    """Spread n submission timestamps over the 40 days preceding NOW (>= 1 day apart)."""
    if n <= 0:
        return []
    if all_recent:
        days = sorted([12, 9, 6, 3][:n] if n <= 4 else list(range(13, 13 - n, -1)), reverse=True)
    else:
        step = max(2, 36 // max(n, 1))
        days = [max(2, min(39, 39 - i * step - rng.randint(0, 1))) for i in range(n)]
        for i in range(1, len(days)):
            if days[i] >= days[i - 1]:
                days[i] = max(1, days[i - 1] - 1)
    return [NOW - timedelta(days=int(d), hours=rng.randint(1, 8)) for d in days]


def band_sequence(target_band: float, n: int, rng: random.Random) -> list[float]:
    """Produce n attempt bands (+/-0.5 jitter) averaging cleanly to target_band."""
    if n == 1:
        return [target_band]
    vals = []
    for i in range(n):
        offset = 0.0 if n >= 2 and i == n - 1 and n % 2 == 1 else (0.5 if (i + rng.randint(0, 1)) % 2 == 0 else -0.5)
        vals.append(min(9.0, max(4.0, target_band + offset)))
    window = MOCK_BAND_ATTEMPTS if n <= MOCK_BAND_ATTEMPTS else PRACTICE_BAND_ATTEMPTS
    if abs(sum(vals[-window:]) / len(vals[-window:]) - target_band) >= 0.25:
        vals = [target_band] * n
    return vals


def _pick_lr_tests(pool: list[dict], cfg: dict, n: int) -> list[dict]:
    rates = cfg.get("qtype_rates", {})
    pref_qt = next(iter(rates), None) or next(iter(cfg.get("trend_rates", {})), None)
    if pref_qt:
        has_qt = [t for t in pool if any(qt == pref_qt for s in t["sections"] for _, qt in s["questions"])]
        pool = has_qt + [t for t in pool if t not in has_qt]
    return [pool[i % len(pool)] for i in range(n)]


def synth_lr_skill(skill: str, cfg: dict, pool: list[dict], diff_map: dict,
                   rng: random.Random, idx_offset: int) -> tuple[list, list]:
    """Synthesize L/R attempts and question-level answers matching spec targets."""
    n = cfg["n"]
    chosen = _pick_lr_tests(pool, cfg, n)
    times = spread_timestamps(n, rng, cfg.get("all_practice_recent", False))
    bands = band_sequence(cfg["band"], n, rng)
    if cfg.get("difficulty_bias"):
        return _synth_lr_difficulty_bias(skill, chosen, times, bands, diff_map, rng, idx_offset)

    cap_left = dict(cfg.get("qtype_cap") or {})
    trend_rates = cfg.get("trend_rates") or {}
    q_rates = cfg.get("qtype_rates") or {}
    default_rate = cfg.get("default_rate", 0.70)
    atts, ans = [], []
    for i, (test, ts, band) in enumerate(zip(chosen, times, bands)):
        aid = f"att-{idx_offset}-{skill}-{i+1}"
        att_ans = []
        for s in test["sections"]:
            for qnum, (qid, qt) in enumerate(s["questions"], start=1):
                if qt in cap_left:
                    rem_n, rem_c = cap_left[qt]
                    if rem_n <= 0:
                        continue
                    is_ok = rem_c > 0 and (rng.random() < (rem_c / rem_n) or rem_n == rem_c)
                    cap_left[qt] = (rem_n - 1, rem_c - (1 if is_ok else 0))
                else:
                    p = trend_rates[qt][i] if (qt in trend_rates and i < len(trend_rates[qt])) else q_rates.get(qt, default_rate)
                    is_ok = rng.random() < p
                att_ans.append({"attempt_id": aid, "test_id": test["id"], "skill": skill, "question_type": qt,
                                "question_id": qid, "is_correct": bool(is_ok), "submitted_at": ts.isoformat(), "_n": qnum})
        atts.append({"id": aid, "test_id": test["id"], "skill": skill, "mode": cfg["mode"], "status": "scored",
                     "band": band, "question_count": 40, "answered_non_empty": len(att_ans),
                     "started_at": (ts - timedelta(minutes=40)).isoformat(), "submitted_at": ts.isoformat(),
                     "is_valid_study": True})
        ans.extend(att_ans)
    return atts, ans


def _synth_lr_difficulty_bias(skill: str, chosen: list[dict], times: list[datetime], bands: list[float],
                              diff_map: dict, rng: random.Random, idx_offset: int) -> tuple[list, list]:
    """V19: fail low-b TFNG items and pass high-b matching items at ~50% raw rate."""
    tfng_all = sorted([(diff_map.get(q, 0.0), t["id"], q) for t in chosen for s in t["sections"]
                       for q, qt in s["questions"] if qt == "true_false_not_given"])
    match_all = sorted([(diff_map.get(q, 0.0), t["id"], q) for t in chosen for s in t["sections"]
                        for q, qt in s["questions"] if qt == "matching"], reverse=True)
    tfng_keep = {q for _, _, q in tfng_all[:12]}
    match_keep = {q for _, _, q in match_all[:11]}
    tfng_fail = {q for _, _, q in tfng_all[:6]}
    match_pass = {q for _, _, q in match_all[:5]}
    atts, ans = [], []
    for i, (test, ts, band) in enumerate(zip(chosen, times, bands)):
        aid = f"att-{idx_offset}-{skill}-{i+1}"
        att_ans = []
        for s in test["sections"]:
            for qnum, (qid, qt) in enumerate(s["questions"], start=1):
                if qt == "true_false_not_given":
                    if qid not in tfng_keep:
                        continue
                    is_ok = qid not in tfng_fail
                elif qt == "matching":
                    if qid not in match_keep:
                        continue
                    is_ok = qid in match_pass
                else:
                    is_ok = rng.random() < 0.90
                att_ans.append({"attempt_id": aid, "test_id": test["id"], "skill": skill, "question_type": qt,
                                "question_id": qid, "is_correct": bool(is_ok), "submitted_at": ts.isoformat(), "_n": qnum})
        atts.append({"id": aid, "test_id": test["id"], "skill": skill, "mode": "practice", "status": "scored",
                     "band": band, "question_count": 40, "answered_non_empty": len(att_ans),
                     "started_at": (ts - timedelta(minutes=40)).isoformat(), "submitted_at": ts.isoformat(),
                     "is_valid_study": True})
        ans.extend(att_ans)
    return atts, ans


def synth_ws_skill(skill: str, cfg: dict, pool: list[dict], rng: random.Random, idx_offset: int) -> tuple[list, list, list]:
    """Synthesize Writing/Speaking attempts, official criterion_scores, and writing_task_rows."""
    n = cfg["n"]
    # Prefer writing tests with prompt_category=None so prompt_type_label resolves to "Task 1"/"Task 2"
    plain = [t for t in pool if all(not s.get("prompt_category") for s in t["sections"])]
    tests = plain or pool
    chosen = [tests[i % len(tests)] for i in range(n)]
    times = spread_timestamps(n, rng)
    bands = band_sequence(cfg["band"], n, rng)
    crits = WRITING_CRITERIA if skill == "writing" else SPEAKING_CRITERIA
    weak_c, weak_task = cfg.get("weak_criterion"), cfg.get("weak_task")
    atts, crit_rows, w_rows = [], [], []
    for i, (test, ts, band) in enumerate(zip(chosen, times, bands)):
        aid = f"att-{idx_offset}-{skill}-{i+1}"
        atts.append({"id": aid, "test_id": test["id"], "skill": skill, "mode": cfg["mode"], "status": "scored",
                     "band": band, "word_count": 310 if skill == "writing" else None,
                     "started_at": (ts - timedelta(minutes=30)).isoformat(), "submitted_at": ts.isoformat(),
                     "is_valid_study": True})
        for tno in ([1, 2] if skill == "writing" else [0]):
            t_scores = []
            for c in crits:
                if c == weak_c or (weak_c == "TA" and tno == 1) or (weak_c == "TR" and tno == 2):
                    score = max(3.5, band - 1.0)
                elif weak_task == tno:
                    score = max(4.0, band - 0.5)
                else:
                    score = min(9.0, band + (0.5 if weak_c else 0.0))
                crit_rows.append({"skill": skill, "attempt_id": aid, "test_id": test["id"],
                                  "submitted_at": ts.isoformat(), "code": c, "task_no": tno,
                                  "band": float(score), "comment": "Cần cải thiện"})
                t_scores.append(float(score))
            if skill == "writing":
                sec = next((s for s in test["sections"] if s.get("order_no") == tno), {})
                w_rows.append({"attempt_id": aid, "task_type": f"task{tno}",
                               "prompt_category": sec.get("prompt_category"), "band": sum(t_scores) / len(t_scores)})
    return atts, crit_rows, w_rows
