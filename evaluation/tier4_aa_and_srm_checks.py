"""Sample Ratio Mismatch (SRM) and A/A balance sanity checks for Tier 4."""
from typing import Any, Mapping, Optional

import numpy as np
import pandas as pd
from scipy import stats

from tier3_funnel_metrics import compute_tier3_funnel


def srm_check(counts: Mapping[str, int], expected_p: float = 0.5) -> dict[str, Any]:
    """Chi-square test for treatment/control allocation vs expected_p (alert if p < 0.001)."""
    n_t = int(counts.get("treatment", 0))
    n_c = int(counts.get("control", 0))
    total = n_t + n_c
    if total == 0:
        return {"n_treatment": 0, "n_control": 0, "total": 0, "expected_p": expected_p,
                "chi2": 0.0, "p": 1.0, "alert": False, "warning": None}
    exp = [total * expected_p, total * (1.0 - expected_p)]
    chi2, p_val = stats.chisquare([n_t, n_c], f_exp=exp)
    alert = bool(float(p_val) < 0.001)
    warn = "random có thể lỗi, không diễn giải hiệu ứng" if alert else None
    return {"n_treatment": n_t, "n_control": n_c, "total": total, "expected_p": expected_p,
            "chi2": float(chi2), "p": float(p_val), "alert": alert, "warning": warn}


def _two_prop_p(k1: int, n1: int, k2: int, n2: int) -> float:
    if min(n1, n2) == 0:
        return 1.0
    table = np.array([[k1, max(0, n1 - k1)], [k2, max(0, n2 - k2)]])
    if (table.sum(axis=0) == 0).any():
        return 1.0
    _, p, _, _ = stats.chi2_contingency(table, correction=False)
    return float(p)


def aa_test(
    impressions_df: pd.DataFrame,
    attempts_df: pd.DataFrame,
    answers_df: Optional[pd.DataFrame] = None,
    expected_p: float = 0.5,
) -> dict[str, Any]:
    """Compare identical A/A arms on allocation SRM, 24h start rate, and answer accuracy."""
    arm_counts = impressions_df["arm"].value_counts().to_dict() if not impressions_df.empty else {}
    srm = srm_check({str(k): int(v) for k, v in arm_counts.items()}, expected_p=expected_p)
    funnel = compute_tier3_funnel(impressions_df, attempts_df, n_boot=200)
    by_arm = funnel.get("by_arm", {})
    t_info = by_arm.get("treatment", {}).get("start_rate_24h", {"rate": 0.0, "n": 0})
    c_info = by_arm.get("control", {}).get("start_rate_24h", {"rate": 0.0, "n": 0})
    p_start = _two_prop_p(round(t_info["rate"] * t_info["n"]), t_info["n"],
                          round(c_info["rate"] * c_info["n"]), c_info["n"])

    p_outcome = None
    if answers_df is not None and not answers_df.empty and "arm" in answers_df.columns:
        t_ans = answers_df[answers_df["arm"] == "treatment"]["is_correct"].astype(int)
        c_ans = answers_df[answers_df["arm"] == "control"]["is_correct"].astype(int)
        p_outcome = _two_prop_p(int(t_ans.sum()), len(t_ans), int(c_ans.sum()), len(c_ans))

    passed = (not srm["alert"]) and (p_start >= 0.05) and (p_outcome is None or p_outcome >= 0.05)
    return {
        "srm": srm,
        "start_rate_treatment": float(t_info["rate"]),
        "start_rate_control": float(c_info["rate"]),
        "p_start_rate": p_start,
        "p_outcome": p_outcome,
        "aa_passed": bool(passed),
    }
