"""Simulation-based verification suite for Tier 3 & Tier 4 statistical pipelines.

Runs Monte Carlo replicates with known true effects (OR, d, SRM, funnel rates) and
writes reports/tier34_pipeline_check.{md,json} clearly stamped `data_origin='simulated'`.
"""
import argparse
import json
import math
import sys
from pathlib import Path
from typing import Any

import numpy as np
import statsmodels

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from simulate_tier34_synthetic_logs import generate_synthetic_logs  # noqa: E402
from tier3_funnel_metrics import compute_tier3_funnel  # noqa: E402
from tier4_aa_and_srm_checks import srm_check  # noqa: E402
from tier4_mrt_analysis import analyze_mrt  # noqa: E402
from tier4_rct_analysis import analyze_rct  # noqa: E402

BANNER = "> ⚠️ DỮ LIỆU MÔ PHỎNG — chỉ kiểm chứng pipeline phân tích. KHÔNG phải kết quả hiệu quả của hệ thống trên người học thật."
DEFAULT_OUT_DIR = HERE / "reports"
SEED = 20261218


def _mrt_replicates(n_reps: int, true_or: float, seed_offset: int) -> list[dict[str, Any]]:
    fits = []
    for r in range(n_reps):
        sim = generate_synthetic_logs(
            true_or_mrt=true_or, n_learners=120, decisions_per_learner=8,
            n_rct_per_arm=0, attrition=0.0, seed=SEED + seed_offset + r,
        )
        res = analyze_mrt(sim["impressions"], sim["attempts"], sim["answers"],
                          experiment_key="mrt_sim", include_secondary=False)
        g = res["primary_gee_or"]
        if g.get("ok"):
            fits.append(g)
    return fits


def _rct_replicates(n_reps: int, true_d: float, seed_offset: int) -> list[dict[str, Any]]:
    fits = []
    for r in range(n_reps):
        sim = generate_synthetic_logs(
            true_d_rct=true_d, n_learners=0, decisions_per_learner=0,
            n_rct_per_arm=33, rho_rct=0.7, attrition=0.0, include_practice_sessions=False,
            seed=SEED + seed_offset + r,
        )
        res = analyze_rct(sim["assignments"], sim["attempts"], experiment_key="rct_sim")
        anc = res["itt_ancova"]
        if anc.get("ok"):
            fits.append(anc)
    return fits


def run_pipeline_check(
    n_mrt: int = 200,
    n_rct: int = 500,
    out_dir: Path = DEFAULT_OUT_DIR,
) -> dict[str, Any]:
    """Run all 6 Monte Carlo verification checks and save JSON + Markdown outputs."""
    mrt_null = _mrt_replicates(n_mrt, true_or=1.0, seed_offset=1000)
    mrt_alt = _mrt_replicates(n_mrt, true_or=1.5, seed_offset=5000)
    rct_alt = _rct_replicates(n_rct, true_d=0.5, seed_offset=10000)
    rct_null = _rct_replicates(n_rct, true_d=0.0, seed_offset=20000)

    mrt_t1 = float(np.mean([g["p"] < 0.05 for g in mrt_null]))
    mrt_cov = float(np.mean([g["or_ci_low"] <= 1.5 <= g["or_ci_high"] for g in mrt_alt]))
    mrt_bias = float(np.mean([g["coef"] for g in mrt_alt]) - math.log(1.5))
    rct_pow = float(np.mean([a["p"] < 0.05 for a in rct_alt]))
    rct_t1 = float(np.mean([a["p"] < 0.05 for a in rct_null]))

    srm_bad = srm_check({"treatment": 600, "control": 400}, expected_p=0.5)
    srm_good = srm_check({"treatment": 500, "control": 500}, expected_p=0.5)

    sim_f = generate_synthetic_logs(n_learners=120, decisions_per_learner=8, start_rate=0.45, follow_rate=0.60, seed=SEED)
    funnel = compute_tier3_funnel(sim_f["impressions"], sim_f["attempts"], n_boot=1000)["overall"]
    start_in_ci = funnel["start_rate_24h"]["ci_low"] <= 0.45 <= funnel["start_rate_24h"]["ci_high"]
    follow_in_ci = funnel["follow_rate_7d"]["ci_low"] <= 0.60 <= funnel["follow_rate_7d"]["ci_high"]

    checks = {
        "mrt_type1_error": {"value": mrt_t1, "target": [0.02, 0.09], "n_reps": len(mrt_null), "pass": 0.02 <= mrt_t1 <= 0.09},
        "mrt_ci_coverage_and_bias": {
            "coverage": mrt_cov, "log_or_bias": mrt_bias, "target_cov": [0.90, 0.98],
            "target_abs_bias": 0.1, "n_reps": len(mrt_alt), "pass": 0.90 <= mrt_cov <= 0.98 and abs(mrt_bias) < 0.1,
        },
        "rct_power": {"value": rct_pow, "target": [0.70, 0.90], "n_reps": len(rct_alt), "pass": 0.70 <= rct_pow <= 0.90},
        "rct_type1_error": {"value": rct_t1, "target": [0.02, 0.09], "n_reps": len(rct_null), "pass": 0.02 <= rct_t1 <= 0.09},
        "srm_check": {"p_60_40": srm_bad["p"], "alert_60_40": srm_bad["alert"], "p_50_50": srm_good["p"],
                      "alert_50_50": srm_good["alert"], "pass": bool(srm_bad["alert"] and not srm_good["alert"])},
        "funnel_recovery": {"start_rate": funnel["start_rate_24h"], "follow_rate": funnel["follow_rate_7d"],
                            "start_in_ci": bool(start_in_ci), "follow_in_ci": bool(follow_in_ci),
                            "pass": bool(start_in_ci and follow_in_ci)},
    }
    payload = {"data_origin": "simulated", "statsmodels_version": statsmodels.__version__, "seed": SEED, "checks": checks}
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "tier34_pipeline_check.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    md = [
        BANNER,
        "",
        "# Kiểm chứng kỹ thuật pipeline Tầng 3–4 (dữ liệu mô phỏng)",
        "",
        f"- **Phiên bản `statsmodels`:** `{statsmodels.__version__}` | **Seed:** `{SEED}` | **Nguồn dữ liệu:** `simulated`",
        "",
        "| Kiểm chứng | Kết quả đo được | Ngưỡng kỳ vọng | Đạt |",
        "|---|---|---|---|",
        f"| 1. Sai số loại I MRT (`true_or=1`, n={len(mrt_null)}) | `{mrt_t1:.3f}` | `[0,02; 0,09]` | {'Có' if checks['mrt_type1_error']['pass'] else 'Không'} |",
        f"| 2. Độ phủ CI & bias MRT (`true_or=1,5`, n={len(mrt_alt)}) | phủ `{mrt_cov:.3f}`, bias `{mrt_bias:+.4f}` | `[0,90; 0,98]`, `|bias| < 0,1` | {'Có' if checks['mrt_ci_coverage_and_bias']['pass'] else 'Không'} |",
        f"| 3. Power RCT (`true_d=0,5`, 33/nhóm, ρ=0,7, n={len(rct_alt)}) | `{rct_pow:.3f}` | `[0,70; 0,90]` | {'Có' if checks['rct_power']['pass'] else 'Không'} |",
        f"| 4. Sai số loại I RCT (`true_d=0`, n={len(rct_null)}) | `{rct_t1:.3f}` | `[0,02; 0,09]` | {'Có' if checks['rct_type1_error']['pass'] else 'Không'} |",
        f"| 5. SRM (60/40 vs 50/50) | 60/40 alert=`{srm_bad['alert']}` (p={srm_bad['p']:.2e}); 50/50 alert=`{srm_good['alert']}` | 60/40 báo, 50/50 không | {'Có' if checks['srm_check']['pass'] else 'Không'} |",
        f"| 6. Funnel (start=0,45; follow=0,60) | start `{funnel['start_rate_24h']['rate']:.3f}` [{funnel['start_rate_24h']['ci_low']:.3f}; {funnel['start_rate_24h']['ci_high']:.3f}]; follow `{funnel['follow_rate_7d']['rate']:.3f}` [{funnel['follow_rate_7d']['ci_low']:.3f}; {funnel['follow_rate_7d']['ci_high']:.3f}] | Giá trị thật trong CI 95% | {'Có' if checks['funnel_recovery']['pass'] else 'Không'} |",
    ]
    (out_dir / "tier34_pipeline_check.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    return payload


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--n-mrt", type=int, default=200)
    ap.add_argument("--n-rct", type=int, default=500)
    ap.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR)
    args = ap.parse_args()
    res = run_pipeline_check(n_mrt=args.n_mrt, n_rct=args.n_rct, out_dir=args.out_dir)
    passed = all(c["pass"] for c in res["checks"].values())
    print(f"Pipeline check finished (all_pass={passed}) -> {args.out_dir / 'tier34_pipeline_check.md'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
