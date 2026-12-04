"""
Live leniency check for Writing Task 2 (spec 009): does the grader stay below the limits a strict
examiner would respect on unfinished, short, off-topic or error-dense essays, and stay high on a
good one?

Each case in tests/fixtures/writing_leniency_cases.json carries max_ta / max_cc / max_lr / max_gra /
max_overall (upper limits) or min_overall (a floor). Every case runs the production grading stage,
grade_task2_with_ceilings: classifier, band ladder, the live Langfuse grade prompt and the code-owned
ceilings. Synthesis and rewrite are skipped: they do not change the bands and cost a second call.

Costs one LLM call per case. Not a pytest; run on purpose:
  cd ai-engine && .venv/bin/python scripts/evaluate_grading_leniency.py [--out results.json]
"""
from __future__ import annotations

import argparse
import asyncio
import json
import logging
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from services.writing.task2_reference_pipeline import grade_task2_with_ceilings  # noqa: E402

CASES = ROOT / "tests" / "fixtures" / "writing_leniency_cases.json"
CRITERIA = ("ta", "cc", "lr", "gra", "overall")
logger = logging.getLogger("leniency")


async def grade_case(case: dict) -> dict:
    if case.get("task", "task2") != "task2":
        raise ValueError(f"{case['id']}: only Task 2 cases are supported")
    graded = await grade_task2_with_ceilings(case["prompt"], case["essay"])
    out = graded.results
    return {"ta": out.ta.band, "cc": out.cc.band, "lr": out.lr.band, "gra": out.gra.band,
            "overall": out.overall_band, "task_flags": out.task_flags,
            "ceilings": [f"{c.criterion}:{c.rule}<={c.max_band}{'*' if c.lowered else ''}"
                         for c in graded.ceilings.items]}


def failures(case: dict, bands: dict) -> list[str]:
    """Limits the bands broke; an empty list means the case passed."""
    broken = [f"{k} {bands[k]}>{case[f'max_{k}']}" for k in CRITERIA
              if case.get(f"max_{k}") is not None and bands[k] > case[f"max_{k}"]]
    if case.get("min_overall") is not None and bands["overall"] < case["min_overall"]:
        broken.append(f"overall {bands['overall']}<{case['min_overall']}")
    return broken


async def run(cases: list[dict], concurrency: int) -> list[dict]:
    semaphore = asyncio.Semaphore(concurrency)

    async def one(case: dict) -> dict:
        async with semaphore:
            started = time.perf_counter()
            try:
                bands = await grade_case(case)
            except Exception as error:   # one broken case must not hide the others
                return {"id": case["id"], "words": case.get("words"), "error": repr(error), "fails": ["ERROR"]}
            return {"id": case["id"], "words": case.get("words"), **bands, "fails": failures(case, bands),
                    "seconds": round(time.perf_counter() - started, 1)}

    return list(await asyncio.gather(*(one(case) for case in cases)))


def report(rows: list[dict]) -> None:
    for row in rows:
        if "error" in row:
            logger.info("%-30s %4sw  ERROR %s", row["id"], row["words"], row["error"])
            continue
        verdict = "FAIL " + ", ".join(row["fails"]) if row["fails"] else "ok"
        logger.info("%-30s %4sw  TA %.1f CC %.1f LR %.1f GRA %.1f => %.1f  %s",
                    row["id"], row["words"], row["ta"], row["cc"], row["lr"], row["gra"], row["overall"], verdict)
        logger.info("%34s flags=%s ceilings=%s", "", row["task_flags"], " ".join(row["ceilings"]) or "-")
    logger.info("Passed %d/%d cases", sum(not row["fails"] for row in rows), len(rows))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[1])
    parser.add_argument("--cases", type=Path, default=CASES)
    parser.add_argument("--out", type=Path, help="write per-case results as JSON")
    parser.add_argument("--concurrency", type=int, default=4)
    args = parser.parse_args()
    logging.basicConfig(level=logging.WARNING, format="%(message)s")
    logger.setLevel(logging.INFO)

    rows = asyncio.run(run(json.loads(args.cases.read_text(encoding="utf-8")), args.concurrency))
    report(rows)
    if args.out:
        args.out.write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
