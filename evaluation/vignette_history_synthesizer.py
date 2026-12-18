"""Orchestrate deterministic learner attempt history synthesis from vignette specs.

Assembles goal, chronologically ordered attempts, L/R answers, W/S criteria, and
mock_pool, and asserts synthesized current_bands() match each spec target.
"""
import random
import sys
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

EVAL_DIR = Path(__file__).resolve().parent
BACKEND_DIR = EVAL_DIR.parent / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.services.learner_journey.current_band_calculator import current_bands  # noqa: E402
from app.services.learner_journey.journey_constants import VN_TZ  # noqa: E402
from vignette_scenario_specs import NOW_ISO, SEED  # noqa: E402
from vignette_skill_synthesizers import synth_lr_skill, synth_ws_skill  # noqa: E402

NOW = datetime.fromisoformat(NOW_ISO)


def _skill_tests(catalog_a: list[dict], skill: str, mode: str) -> list[dict]:
    if mode == "mock":
        pool = [t for t in catalog_a if t["skill"] == skill and t["allowed_mode"] == "mock"]
    else:
        pool = [t for t in catalog_a if t["skill"] == skill and t["allowed_mode"] in ("practice", "both")]
    return pool or [t for t in catalog_a if t["skill"] == skill]


def synthesize_scenario(spec: dict, index: int, catalog_data: dict) -> dict[str, Any]:
    """Build complete synthetic JourneyInputs & Engine B state for one vignette spec."""
    rng = random.Random(SEED + index)
    catalog_a = catalog_data["catalog_a"]
    diff_map = catalog_data["difficulty_map"]
    g = spec["goal"]
    test_date = (NOW.astimezone(VN_TZ).date() + timedelta(days=g["exam_days"])).isoformat()
    goal = {k: g[k] for k in ("target_overall", "target_listening", "target_reading", "target_writing", "target_speaking")}
    goal["test_date"] = test_date

    attempts, lr_answers, criterion_rows, writing_task_rows = [], [], [], []
    for sk in ("listening", "reading", "writing", "speaking"):
        cfg = spec["skills"].get(sk)
        if not cfg:
            continue
        pool = _skill_tests(catalog_a, sk, cfg["mode"])
        if sk in ("listening", "reading"):
            a, ans = synth_lr_skill(sk, cfg, pool, diff_map, rng, index)
            attempts.extend(a)
            lr_answers.extend(ans)
        else:
            a, cr, wr = synth_ws_skill(sk, cfg, pool, rng, index)
            attempts.extend(a)
            criterion_rows.extend(cr)
            writing_task_rows.extend(wr)

    attempts_asc = sorted(attempts, key=lambda x: x["submitted_at"])
    attempts_desc = list(reversed(attempts_asc))
    lr_answers.sort(key=lambda x: (x["submitted_at"], x.pop("_n")))
    done_ids = {a["test_id"] for a in attempts}
    mock_pool = {
        sk: {"remaining": sum(1 for t in catalog_a if t["skill"] == sk and t["allowed_mode"] == "mock" and t["id"] not in done_ids),
             "open_attempt_id": None}
        for sk in ("listening", "reading", "writing", "speaking")
    }
    bands = current_bands(attempts_asc, goal)
    for sk, cfg in spec["skills"].items():
        expected_b = None if cfg is None else cfg["band"]
        assert bands[sk]["band"] == expected_b, f"{spec['id']} {sk}: got {bands[sk]['band']} != {expected_b}"
    return {
        "spec": spec, "goal": goal, "bands": bands, "mock_pool": mock_pool,
        "attempts_asc": attempts_asc, "attempts_desc": attempts_desc, "lr_answers": lr_answers,
        "criterion_rows": criterion_rows, "writing_task_rows": writing_task_rows,
    }
