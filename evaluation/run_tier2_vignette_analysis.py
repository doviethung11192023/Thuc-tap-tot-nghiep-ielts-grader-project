"""Entrypoint for Tier 2 blind vignette rating analysis.

Refuses to run (exits with code 2, creating no files) if real filled scoresheet
evaluation/data/expert/round1_filled.xlsx is not yet present.
"""
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

import numpy as np

EVAL_DIR = Path(__file__).resolve().parent
if str(EVAL_DIR) not in sys.path:
    sys.path.insert(0, str(EVAL_DIR))

from tier2_rating_loader import CRITERIA, METHODS, load_and_validate_round  # noqa: E402
from tier2_report_renderer import render_tier2_report  # noqa: E402
from tier2_statistics import (  # noqa: E402
    binomial_choice_test, bootstrap_diff_ci, describe_array, friedman_with_kendall_w,
    holm_adjust, icc_a1_bootstrap_ci, wilcoxon_pair,
)

FROZEN_DIR = EVAL_DIR / "data" / "vignettes_frozen_2026-12-18"
DEFAULT_R1_XLSX = EVAL_DIR / "data" / "expert" / "round1_filled.xlsx"
DEFAULT_R2_XLSX = EVAL_DIR / "data" / "expert" / "round2_filled.xlsx"
DEFAULT_KEY1 = FROZEN_DIR / "key_round1.json"
DEFAULT_KEY2 = FROZEN_DIR / "key_round2.json"
DEFAULT_FULL = FROZEN_DIR / "vignettes_full.json"
DEFAULT_OUT_JSON = EVAL_DIR / "reports" / "tier2_results.json"
DEFAULT_OUT_MD = EVAL_DIR / "reports" / "tier2_report.md"

PAIRS = [("engine_a", "b1", "Engine A vs B1"), ("engine_b", "b1", "Engine B vs B1"), ("engine_a", "engine_b", "Engine A vs Engine B")]
WRITING_SPEAKING_IDS = {"V06", "V07", "V08", "V17", "V18"}


def _git_commit() -> str:
    try:
        return subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], cwd=EVAL_DIR.parent, text=True).strip()
    except Exception:
        return "unknown"


def _compute_stability(r1: dict[str, Any], r2: dict[str, Any]) -> dict[str, Any]:
    r1_by_vid = {s["vignette_id"]: s for s in r1["scenarios"]}
    comp1, comp2, item1, item2 = [], [], [], []
    best_same = 0
    for s2 in r2["scenarios"]:
        s1 = r1_by_vid[s2["vignette_id"]]
        if s1["best_method"] == s2["best_method"]:
            best_same += 1
        for m in METHODS:
            comp1.append(s1["by_method"][m]["composite"])
            comp2.append(s2["by_method"][m]["composite"])
            for crit in CRITERIA:
                item1.append(s1["by_method"][m]["scores"][crit])
                item2.append(s2["by_method"][m]["scores"][crit])
    a1, a2 = np.asarray(item1, dtype=float), np.asarray(item2, dtype=float)
    exact_pct = float(np.mean(a1 == a2) * 100.0)
    within1_pct = float(np.mean(np.abs(a1 - a2) <= 1.0) * 100.0)
    return {
        "n_scenarios": len(r2["scenarios"]), "n_composites": len(comp1), "n_items": len(item1),
        "composite_icc": icc_a1_bootstrap_ci(np.asarray(comp1), np.asarray(comp2)),
        "item_icc": icc_a1_bootstrap_ci(a1, a2),
        "exact_match_pct": exact_pct, "within_1_pct": within1_pct, "best_same_count": best_same,
    }


def _subgroup_means(scenarios: list[dict[str, Any]]) -> list[dict[str, Any]]:
    all_vids = {s["vignette_id"] for s in scenarios}
    groups = [
        ("Sắp thi", {"V04", "V18"}),
        ("Ít dữ liệu hoặc chưa có band", {"V01", "V02", "V12"}),
        ("Writing/Speaking", WRITING_SPEAKING_IDS),
        ("Listening/Reading", all_vids - WRITING_SPEAKING_IDS),
        ("Dạng yếu thay đổi theo thời gian", {"V13", "V14"}),
        ("Độ khó câu", {"V19"}),
    ]
    out = []
    for name, vids in groups:
        sub = [s for s in scenarios if s["vignette_id"] in vids]
        means = {m: (float(np.mean([s["by_method"][m]["composite"] for s in sub])) if sub else 0.0) for m in METHODS}
        out.append({"name": name, "n": len(sub), "means": means})
    return out


def analyze_tier2(
    r1_xlsx: Path = DEFAULT_R1_XLSX, r2_xlsx: Optional[Path] = DEFAULT_R2_XLSX,
    key1_path: Path = DEFAULT_KEY1, key2_path: Path = DEFAULT_KEY2,
    full_path: Optional[Path] = DEFAULT_FULL,
    out_json: Optional[Path] = DEFAULT_OUT_JSON, out_md: Optional[Path] = DEFAULT_OUT_MD,
) -> dict[str, Any]:
    """Run full Tier 2 statistical & qualitative pipeline and write JSON/Markdown outputs."""
    r1 = load_and_validate_round(r1_xlsx, key1_path, full_path, filter_practice=True)
    scens = r1["scenarios"]
    vec = lambda m, k=None: np.asarray([s["by_method"][m]["composite"] if k is None else s["by_method"][m]["scores"][k] for s in scens], dtype=float)

    descriptive = {m: {**{c: describe_array(vec(m, c)) for c in CRITERIA}, "composite": describe_array(vec(m))} for m in METHODS}
    friedman = friedman_with_kendall_w(vec("engine_a"), vec("engine_b"), vec("b1"))
    prim_rows = []
    for m1, m2, lbl in PAIRS:
        w = wilcoxon_pair(vec(m1), vec(m2))
        b = bootstrap_diff_ci(vec(m1), vec(m2))
        prim_rows.append({"m1": m1, "m2": m2, "label": lbl, **w, **b})
    for row, adj in zip(prim_rows, holm_adjust([r["p"] for r in prim_rows])):
        row["p_holm"] = adj

    sec_rows = []
    for crit in CRITERIA:
        for m1, m2, lbl in PAIRS:
            sec_rows.append({"criterion": crit, "label": lbl, **wilcoxon_pair(vec(m1, crit), vec(m2, crit))})
    for row, adj in zip(sec_rows, holm_adjust([r["p"] for r in sec_rows])):
        row["p_holm"] = adj

    n_sc = len(scens)
    best_choice = {m: binomial_choice_test(sum(1 for s in scens if s["best_method"] == m), n_sc) for m in METHODS}
    per_scenario = [
        {"vignette_id": s["vignette_id"], "intent": s["intent"], "best_method": s["best_method"], "note": s["note"],
         "composites": {m: s["by_method"][m]["composite"] for m in METHODS}}
        for s in scens
    ]
    qualitative = {m: [{"vignette_id": s["vignette_id"], "note": s["note"]} for s in scens if s["best_method"] == m and s["note"]] for m in METHODS}

    r2_loaded = load_and_validate_round(r2_xlsx, key2_path, full_path, filter_practice=False) if (r2_xlsx and r2_xlsx.exists()) else None
    stability = _compute_stability(r1, r2_loaded) if r2_loaded else None
    results = {
        "meta": {"timestamp": datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds"),
                 "git_commit": _git_commit(), "round1_sha256": r1["sha256"],
                 "round2_sha256": r2_loaded["sha256"] if r2_loaded else None},
        "descriptive": descriptive,
        "primary": {"friedman": friedman, "pairwise": prim_rows},
        "secondary": sec_rows,
        "best_choice": best_choice,
        "subgroups": _subgroup_means(scens),
        "per_scenario": per_scenario,
        "stability": stability,
        "qualitative": qualitative,
    }
    if out_json:
        out_json.parent.mkdir(parents=True, exist_ok=True)
        out_json.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    if out_md:
        out_md.parent.mkdir(parents=True, exist_ok=True)
        out_md.write_text(render_tier2_report(results), encoding="utf-8")
    return results


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if not DEFAULT_R1_XLSX.exists():
        print("Chưa có file chấm thật: evaluation/data/expert/round1_filled.xlsx. Không sinh report.")
        return 2
    analyze_tier2()
    print(f"Đã sinh báo cáo Tầng 2 tại {DEFAULT_OUT_MD.relative_to(EVAL_DIR.parent)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
