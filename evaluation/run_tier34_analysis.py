"""Real-data CLI entrypoint for Tier 3 & Tier 4 evaluation analysis.

Reads Postgres strictly via db_readonly_connection, rejects any simulated rows, and
exits with code 2 (without creating report files) when log tables are absent or empty.
"""
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

import statsmodels

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from db_readonly_connection import connect  # noqa: E402
from tier34_data_readers import (  # noqa: E402
    assert_not_simulated, load_assignments, load_impressions, load_rec_attempts, load_target_type_answers,
)
from tier3_funnel_metrics import compute_tier3_funnel  # noqa: E402
from tier4_mrt_analysis import analyze_mrt  # noqa: E402
from tier4_power_analysis import mde_ancova, mde_ttest, power_summary  # noqa: E402
from tier4_rct_analysis import analyze_rct  # noqa: E402

DEFAULT_OUT_DIR = HERE / "reports"


def _git_commit() -> str:
    try:
        return subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], cwd=HERE.parent, text=True).strip()
    except Exception:
        return "unknown"


def run_real_analysis(conn, out_dir: Path = DEFAULT_OUT_DIR) -> tuple[int, Optional[dict[str, Any]]]:
    """Run Tier 3 & Tier 4 analysis on read-only DB connection; return (exit_code, payload)."""
    impressions = load_impressions(conn)
    attempts = load_rec_attempts(conn)
    if impressions is None or attempts is None:
        print("Tầng 3–4: chưa có dữ liệu (bảng recommendation_impressions chưa tồn tại). "
              "Pipeline đã sẵn sàng, xem reports/tier34_pipeline_check.md.")
        return 2, None
    assert_not_simulated(impressions, "impressions")
    assert_not_simulated(attempts, "attempts")
    if impressions.empty:
        print("Tầng 3–4: chưa có dữ liệu (bảng recommendation_impressions có 0 dòng). "
              "Pipeline đã sẵn sàng, xem reports/tier34_pipeline_check.md.")
        return 2, None

    assignments = load_assignments(conn)
    answers = load_target_type_answers(conn)
    assert_not_simulated(assignments, "assignments")
    assert_not_simulated(answers, "answers")

    funnel = compute_tier3_funnel(impressions, attempts)
    mrt = analyze_mrt(impressions, attempts, answers) if (answers is not None and not answers.empty) else None
    rct = analyze_rct(assignments, attempts) if (assignments is not None and not assignments.empty) else None

    rct_n = 0
    if rct and rct.get("consort"):
        rct_n = min(rct["consort"]["treatment"]["complete_case"], rct["consort"]["control"]["complete_case"])
    algo_versions = sorted(impressions["algorithm_version"].dropna().astype(str).unique().tolist())

    payload = {
        "data_origin": "real",
        "meta": {
            "timestamp": datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds"),
            "git_commit": _git_commit(),
            "statsmodels_version": statsmodels.__version__,
            "n_learners_after_exclusion": int(impressions["learner_key"].nunique()),
            "algorithm_versions": algo_versions,
        },
        "funnel": funnel,
        "mrt": mrt,
        "rct": rct,
        "power_and_mde": {
            "reference": power_summary(),
            "actual_rct_min_per_arm": rct_n,
            "actual_mde_ttest": mde_ttest(rct_n) if rct_n > 1 else None,
            "actual_mde_ancova": mde_ancova(rct_n) if rct_n > 1 else None,
        },
    }
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "tier34_report.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    ov = funnel["overall"]
    md = [
        "# Báo cáo Phân tích Tầng 3–4 (Dữ liệu thật)",
        "",
        f"- **Thời gian:** `{payload['meta']['timestamp']}` | **Git:** `{payload['meta']['git_commit']}` | "
        f"**statsmodels:** `{payload['meta']['statsmodels_version']}`",
        f"- **Số learner sau loại trừ:** `{payload['meta']['n_learners_after_exclusion']}` | **Phiên bản thuật toán:** `{algo_versions}`",
        "",
        "## 1. Tầng 3 — Funnel sử dụng",
        f"- Impressions: `{ov['n_impressions']}` | Learners: `{ov['n_learners']}`",
        f"- `start_and_keep_rate_24h`: `{ov['start_and_keep_rate_24h']['rate']:.3f}` [{ov['start_and_keep_rate_24h']['ci_low']:.3f}; {ov['start_and_keep_rate_24h']['ci_high']:.3f}]",
        f"- `resumed_share`: `{ov['resumed_share']['rate']:.3f}` ({ov['resumed_share']['n_resumed']}/{ov['resumed_share']['n_attributed']})",
        f"- `follow_rate_7d`: `{ov['follow_rate_7d']['rate']:.3f}` [{ov['follow_rate_7d']['ci_low']:.3f}; {ov['follow_rate_7d']['ci_high']:.3f}]",
        f"- Ghi chú: {funnel['note']}",
        "",
        "## 2. Tầng 4a (MRT) & 4b (RCT)",
        f"- MRT: `{mrt['primary_gee_or'] if mrt else 'Chưa có dữ liệu MRT'}`",
        f"- RCT: `{rct['itt_ancova'] if rct else 'Chưa có dữ liệu RCT'}`",
    ]
    (out_dir / "tier34_report.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    return 0, payload


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    with connect() as conn:
        code, _ = run_real_analysis(conn)
    return code


if __name__ == "__main__":
    raise SystemExit(main())
