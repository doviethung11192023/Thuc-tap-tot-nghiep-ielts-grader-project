"""Tier 4b 4-week Pilot RCT analysis (Personalized Roadmap vs B1 Linear Curriculum).

Implements Intention-to-Treat (ITT) ANCOVA `post ~ arm + pre` with HC3 robust SEs,
small-sample bias-corrected Hedges' g (adjusted effect / pooled post SD per 05 §8.2),
CONSORT attrition counts, and exploratory per-protocol analysis.
"""
import math
from typing import Any, Optional

import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy import stats

from tier4_aa_and_srm_checks import srm_check

# Cửa sổ thời gian chuẩn theo 05_EXPERIMENTAL_DESIGN.md §5 & §7
PRE_WINDOW_DAYS = 14
POST_WINDOW_START_DAYS = 24
POST_WINDOW_END_DAYS = 35
PILOT_MIN_PER_ARM = 33
PP_MIN_SESSIONS_PER_WEEK = 2
RCT_WEEKS = 4


def hedges_g_ancova(adj_diff: float, post_t: np.ndarray, post_c: np.ndarray) -> dict[str, float]:
    """Bias-corrected Hedges' g using ANCOVA adjusted diff / pooled post SD (05 §8.2)."""
    n1, n2 = len(post_t), len(post_c)
    if n1 < 2 or n2 < 2:
        return {"hedges_g": 0.0, "ci_low": 0.0, "ci_high": 0.0}
    df = n1 + n2 - 2
    s1, s2 = float(np.var(post_t, ddof=1)), float(np.var(post_c, ddof=1))
    sd_pooled = math.sqrt(((n1 - 1) * s1 + (n2 - 1) * s2) / df)
    if sd_pooled <= 0:
        return {"hedges_g": 0.0, "ci_low": 0.0, "ci_high": 0.0}
    j = 1.0 - 3.0 / (4.0 * df - 1.0)
    g = float(j * (adj_diff / sd_pooled))
    se_g = math.sqrt((n1 + n2) / (n1 * n2) + (g ** 2) / (2.0 * (n1 + n2)))
    z = float(stats.norm.ppf(0.975))
    return {"hedges_g": g, "ci_low": g - z * se_g, "ci_high": g + z * se_g}


def _fit_ancova_hc3(df: pd.DataFrame) -> dict[str, Any]:
    if df.empty or df["arm_treat"].nunique() < 2 or len(df) < 5:
        return {"ok": False, "n_total": int(len(df))}
    X = sm.add_constant(df[["arm_treat", "pre"]].astype(float), has_constant="add")
    fit = sm.OLS(df["post"].astype(float), X).fit(cov_type="HC3")
    coef = float(fit.params["arm_treat"])
    se = float(fit.bse["arm_treat"])
    ci = fit.conf_int().loc["arm_treat"]
    post_t = df.loc[df["arm_treat"] == 1, "post"].to_numpy(dtype=float)
    post_c = df.loc[df["arm_treat"] == 0, "post"].to_numpy(dtype=float)
    g_info = hedges_g_ancova(coef, post_t, post_c)
    return {
        "ok": True,
        "n_treatment": int(len(post_t)),
        "n_control": int(len(post_c)),
        "coef_arm": coef,
        "se_hc3": se,
        "ci_low": float(ci[0]),
        "ci_high": float(ci[1]),
        "p": float(fit.pvalues["arm_treat"]),
        **g_info,
    }


def _extract_learner_outcomes(assignments_df: pd.DataFrame, attempts_df: pd.DataFrame) -> pd.DataFrame:
    att = attempts_df
    if not pd.api.types.is_datetime64_any_dtype(att["submitted_at"]):
        att = att.copy()
        att["submitted_at"] = pd.to_datetime(att["submitted_at"], utc=True)
        att["started_at"] = pd.to_datetime(att["started_at"], utc=True)
    out = assignments_df[["learner_key", "arm"]].copy()
    out["arm_treat"] = (out["arm"] == "treatment").astype(int)
    assign_t = assignments_df[["learner_key", "assigned_at"]]

    lr_scored = att[att["skill"].isin(["listening", "reading"]) & (att["status"] == "scored")
                    & (att["is_valid_lr"] == True) & att["band"].notna() & (att["band"] > 0)]
    if lr_scored.empty:
        out["pre"], out["post"] = float("nan"), float("nan")
    else:
        m = lr_scored.merge(assign_t, on="learner_key", how="inner")
        delta = m["submitted_at"] - m["assigned_at"]
        pre_sub = m[m["mode"].isin(["mock", "placement"])
                    & (delta > pd.Timedelta(days=-PRE_WINDOW_DAYS)) & (delta <= pd.Timedelta(0))].sort_values("submitted_at")
        post_sub = m[(m["mode"] == "mock") & (delta >= pd.Timedelta(days=POST_WINDOW_START_DAYS))
                     & (delta <= pd.Timedelta(days=POST_WINDOW_END_DAYS))].sort_values("submitted_at")
        pre_s = pre_sub.groupby(["learner_key", "skill"])["band"].last().groupby("learner_key").mean()
        post_s = post_sub.groupby(["learner_key", "skill"])["band"].last().groupby("learner_key").mean()
        out["pre"] = out["learner_key"].map(pre_s).astype(float)
        out["post"] = out["learner_key"].map(post_s).astype(float)

    valid_all = att[(att["status"] == "scored") & ((~att["skill"].isin(["listening", "reading"])) | (att["is_valid_lr"] == True))]
    mv = valid_all.merge(assign_t, on="learner_key", how="inner")
    ref = mv["submitted_at"].fillna(mv["started_at"])
    sess_s = mv[(ref > mv["assigned_at"]) & (ref <= mv["assigned_at"] + pd.Timedelta(days=POST_WINDOW_END_DAYS))].groupby("learner_key").size()
    out["n_valid_sessions"] = out["learner_key"].map(sess_s).fillna(0).astype(int)
    out["is_per_protocol"] = out["n_valid_sessions"] >= PP_MIN_SESSIONS_PER_WEEK * RCT_WEEKS
    return out.reset_index(drop=True)


def analyze_rct(
    assignments_df: pd.DataFrame,
    attempts_df: pd.DataFrame,
    experiment_key: Optional[str] = None,
    p_treatment: float = 0.5,
) -> dict[str, Any]:
    """Run Tier 4b ITT ANCOVA (HC3) + Hedges' g, CONSORT attrition, and exploratory PP."""
    assign = assignments_df[assignments_df["arm"].isin(["treatment", "control"])].copy()
    if experiment_key is not None:
        assign = assign[assign["experiment_key"] == experiment_key].copy()
    if assign.empty:
        return {"n_randomized": 0, "error": "Không có learner RCT nào."}
    assign["assigned_at"] = pd.to_datetime(assign["assigned_at"], utc=True)

    df = _extract_learner_outcomes(assign, attempts_df)
    counts = df["arm"].value_counts().to_dict()
    srm = srm_check({str(k): int(v) for k, v in counts.items()}, expected_p=p_treatment)

    consort, attrition = {}, {}
    for arm in ("treatment", "control"):
        sub = df[df["arm"] == arm]
        n_rand = int(len(sub))
        n_pre = int(sub["pre"].notna().sum())
        n_post = int(sub["post"].notna().sum())
        n_cc = int((sub["pre"].notna() & sub["post"].notna()).sum())
        consort[arm] = {"randomized": n_rand, "has_pre": n_pre, "has_post": n_post, "complete_case": n_cc}
        attrition[arm] = float(1.0 - n_cc / n_rand) if n_rand else 0.0

    itt_df = df.dropna(subset=["pre", "post"]).reset_index(drop=True)
    itt_res = _fit_ancova_hc3(itt_df)
    pp_df = itt_df[itt_df["is_per_protocol"]].reset_index(drop=True)
    pp_res = _fit_ancova_hc3(pp_df)

    min_arm = min(consort["treatment"]["complete_case"], consort["control"]["complete_case"])
    is_pilot = min_arm < PILOT_MIN_PER_ARM
    pilot_note = "PILOT — ước lượng effect size, không phải kiểm định khẳng định (05 §5)" if is_pilot else None
    return {
        "n_randomized": int(len(df)),
        "srm": srm,
        "consort": consort,
        "attrition_by_arm": attrition,
        "is_pilot": is_pilot,
        "pilot_note": pilot_note,
        "itt_ancova": itt_res,
        "exploratory_per_protocol": {"label": "exploratory", **pp_res},
    }
