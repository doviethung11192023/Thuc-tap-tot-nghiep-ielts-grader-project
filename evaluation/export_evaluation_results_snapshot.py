"""Export compact non-PII summary snapshot of Tier 1-2 results and Tier 3-4 checks.

Reads evaluation/reports/*.json and writes a single JSON artifact into the worktree
backend so the Admin dashboard displays exact evaluated figures without cross-repo imports.
"""
import argparse
import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
DEFAULT_REPORTS_DIR = HERE / "reports"
DEFAULT_OUT_PATH = (
    HERE.parent.parent
    / "ielts-grader-eval-tracking"
    / "backend"
    / "app"
    / "services"
    / "recommendation_evaluation"
    / "evaluation_results_snapshot.json"
)
SOURCE_FILES = (
    "tier1_results.json",
    "tier2_results.json",
    "tier34_pipeline_check.json",
    "simulated_verification.json",
)
CRITERIA = ("relevance", "personalization", "progression", "completeness", "feasibility", "goal_alignment")
METHODS = ("engine_a", "engine_b", "b1")


def _git_commit() -> str:
    try:
        return subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], cwd=HERE.parent, text=True).strip()
    except Exception:
        return "unknown"


def _load_source(path: Path) -> tuple[dict[str, Any], str]:
    raw = path.read_bytes()
    return json.loads(raw.decode("utf-8")), hashlib.sha256(raw).hexdigest()


def export_snapshot(reports_dir: Path = DEFAULT_REPORTS_DIR, out_path: Path = DEFAULT_OUT_PATH) -> dict[str, Any]:
    """Build snapshot dict from verified evaluation JSON reports and write to out_path."""
    loaded: dict[str, dict[str, Any]] = {}
    shas: dict[str, str] = {}
    for name in SOURCE_FILES:
        data, sha = _load_source(reports_dir / name)
        loaded[name] = data
        shas[name] = sha

    t1, t2 = loaded["tier1_results.json"], loaded["tier2_results.json"]
    t34, sim = loaded["tier34_pipeline_check.json"], loaded["simulated_verification.json"]

    split_key = "main (blank = wrong, as production) | split 0.7"
    real_run = t1["runs"][split_key]
    desc = t2["descriptive"]
    pc = sim["pipeline_check"]

    snapshot = {
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "source_commit": _git_commit(),
        "source_sha256": shas,
        "tier1": {
            "label": "Dữ liệu thật chủ yếu là tài khoản test — minh hoạ quy trình",
            "split_key": split_key,
            "dataset": t1["dataset"],
            "real_split": {
                "cut": real_run["cut"],
                "n_train": real_run["n_train"],
                "n_test": real_run["n_test"],
                "test_learners": real_run["test_learners"],
                "test_attempts": real_run["test_attempts"],
                "test_p_correct": real_run["test_p_correct"],
                "models": real_run["models"],
            },
            "simulated": {
                "cut": pc["cut"],
                "n_train": pc["n_train"],
                "n_test": pc["n_test"],
                "test_learners": pc["test_learners"],
                "test_attempts": pc["test_attempts"],
                "test_p_correct": pc["test_p_correct"],
                "models": pc["models"],
                "weak_type_recovery": sim["weak_type_recovery"],
            },
        },
        "tier2": {
            "limitation": "1 người đánh giá IELTS 8.0, 20 hồ sơ giả định",
            "stability_label": "Chấm lại cùng ngày — cận trên",
            "composite": {
                m: {
                    "mean": desc[m]["composite"]["mean"],
                    "sd": desc[m]["composite"]["sd"],
                    "median": desc[m]["composite"]["median"],
                }
                for m in METHODS
            },
            "friedman": t2["primary"]["friedman"],
            "pairwise": t2["primary"]["pairwise"],
            "best_choice": t2["best_choice"],
            "criteria": {crit: {m: desc[m][crit]["mean"] for m in METHODS} for crit in CRITERIA},
            "stability": t2["stability"],
        },
        "tier34_pipeline_check": {
            "label": "DỮ LIỆU MÔ PHỎNG — kiểm chứng kỹ thuật, không phải kết quả hiệu quả",
            "statsmodels_version": t34["statsmodels_version"],
            "seed": t34["seed"],
            "checks": t34["checks"],
        },
    }

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(snapshot, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return snapshot


def main() -> int:
    ap = argparse.ArgumentParser(description="Export evaluation results snapshot JSON for Admin dashboard")
    ap.add_argument("--reports-dir", type=Path, default=DEFAULT_REPORTS_DIR)
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT_PATH)
    args = ap.parse_args()
    export_snapshot(args.reports_dir, args.out)
    print(f"Exported evaluation snapshot -> {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
