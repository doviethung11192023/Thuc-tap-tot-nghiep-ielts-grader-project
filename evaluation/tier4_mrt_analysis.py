"""Tier 4a Micro-Randomized Trial (MRT) analysis for Engine A L/R impressions.

Matches each randomized impression to the learner's next valid L/R attempt within 7 days,
extracts answers on the impression's target weak question_type, checks SRM and covariate
balance, and fits Exchangeable GEE Binomial (answer-level) + Gaussian sensitivity models.
"""
import json
import math
from typing import Any, Optional

import numpy as np
import pandas as pd
import statsmodels.api as sm

from tier4_aa_and_srm_checks import srm_check

MRT_WINDOW_DAYS = 7


def _extract_weak_key(val: Any) -> Optional[str]:
    if isinstance(val, dict):
        return val.get("key")
    if isinstance(val, str) and val.strip().startswith("{"):
        try:
            return json.loads(val).get("key")
        except Exception:
            return None
    return str(val) if val else None


def _extract_ctx(val: Any, key: str) -> float:
    if isinstance(val, str) and val.strip().startswith("{"):
        try:
            val = json.loads(val)
        except Exception:
            return float("nan")
    if isinstance(val, dict) and val.get(key) is not None:
        try:
            return float(val[key])
        except Exception:
            return float("nan")
    return float("nan")


def _item_test_ids(val: Any) -> set[str]:
    if isinstance(val, str) and val.strip().startswith("["):
        try:
            val = json.loads(val)
        except Exception:
            return set()
    return {str(it["test_id"]) for it in (val or []) if isinstance(it, dict) and it.get("test_id")}


def _smd(x_t: np.ndarray, x_c: np.ndarray) -> float:
    xt, xc = x_t[~np.isnan(x_t)], x_c[~np.isnan(x_c)]
    if len(xt) < 2 or len(xc) < 2:
        return 0.0
    pooled = math.sqrt((float(np.var(xt, ddof=1)) + float(np.var(xc, ddof=1))) / 2.0)
    return float((xt.mean() - xc.mean()) / pooled) if pooled > 0 else 0.0


def _fit_gee(df: pd.DataFrame, outcome_col: str, binomial: bool = True) -> dict[str, Any]:
    if df.empty or df["arm_treat"].nunique() < 2 or df["learner_key"].nunique() < 2:
        return {"ok": False, "n": int(len(df)), "n_learners": int(df["learner_key"].nunique()) if not df.empty else 0}
    work = df.sort_values("learner_key").reset_index(drop=True)
    y = work[outcome_col].astype(float)
    if binomial and y.nunique() < 2:
        return {"ok": False, "n": int(len(work)), "n_learners": int(work["learner_key"].nunique())}
    X = sm.add_constant(work[["arm_treat"]].astype(float), has_constant="add")
    fam = sm.families.Binomial() if binomial else sm.families.Gaussian()
    mod = sm.GEE(y, X, groups=work["learner_key"], family=fam, cov_struct=sm.cov_struct.Exchangeable())
    res = mod.fit()
    coef = float(res.params["arm_treat"])
    se = float(res.bse["arm_treat"])
    ci = res.conf_int().loc["arm_treat"]
    lo, hi = float(ci[0]), float(ci[1])
    out: dict[str, Any] = {
        "ok": True, "n": int(len(work)), "n_learners": int(work["learner_key"].nunique()),
        "coef": coef, "se": se, "ci_low": lo, "ci_high": hi, "p": float(res.pvalues["arm_treat"]),
    }
    if binomial:
        out.update({"or": math.exp(coef), "or_ci_low": math.exp(lo), "or_ci_high": math.exp(hi)})
    return out


def analyze_mrt(
    impressions_df: pd.DataFrame,
    attempts_df: pd.DataFrame,
    answers_df: pd.DataFrame,
    experiment_key: Optional[str] = None,
    p_treatment: float = 0.5,
    include_secondary: bool = True,
) -> dict[str, Any]:
    """Run Tier 4a MRT evaluation: SRM, covariate balance, primary GEE OR, sensitivity & follow."""
    imp = impressions_df[impressions_df["arm"].isin(["treatment", "control"])].copy()
    if experiment_key is not None:
        imp = imp[imp["experiment_key"] == experiment_key].copy()
    if imp.empty:
        return {"n_impressions": 0, "error": "Không có impression MRT hợp lệ."}

    if not pd.api.types.is_datetime64_any_dtype(imp["created_at"]):
        imp["created_at"] = pd.to_datetime(imp["created_at"], utc=True)
    imp["arm_treat"] = (imp["arm"] == "treatment").astype(int)
    counts = imp["arm"].value_counts().to_dict()
    srm = srm_check({str(k): int(v) for k, v in counts.items()}, expected_p=p_treatment)

    balance = {}
    if include_secondary:
        imp["is_reading"] = (imp["priority_skill"] == "reading").astype(float)
        imp["days_left"] = imp["context"].map(lambda c: _extract_ctx(c, "days_left"))
        imp["n_attempts_ctx"] = imp["context"].map(lambda c: _extract_ctx(c, "n_attempts"))
        t_mask = imp["arm_treat"] == 1
        balance = {col: _smd(imp.loc[t_mask, col].to_numpy(), imp.loc[~t_mask, col].to_numpy())
                   for col in ("is_reading", "days_left", "n_attempts_ctx")}

    att = attempts_df
    if not pd.api.types.is_datetime64_any_dtype(att["submitted_at"]):
        att = att.copy()
        att["started_at"] = pd.to_datetime(att["started_at"], utc=True)
        att["submitted_at"] = pd.to_datetime(att["submitted_at"], utc=True)
    valid_lr = att[att["skill"].isin(["listening", "reading"]) & (att["status"] == "scored")
                   & (att["is_valid_lr"] == True) & att["submitted_at"].notna()].sort_values("submitted_at")
    att_by_l = {lk: grp for lk, grp in att.groupby("learner_key")} if include_secondary else {}

    win_ns = MRT_WINDOW_DAYS * 86_400_000_000_000
    imp_ns = imp["created_at"].dt.tz_convert("UTC").dt.tz_localize(None).to_numpy("datetime64[ns]").astype(np.int64)
    val_ns = valid_lr["submitted_at"].dt.tz_convert("UTC").dt.tz_localize(None).to_numpy("datetime64[ns]").astype(np.int64)
    valid_map: dict[Any, tuple[np.ndarray, list[str]]] = {}
    if not valid_lr.empty:
        lks, ids = valid_lr["learner_key"].tolist(), valid_lr["id"].astype(str).tolist()
        order = np.argsort(lks, kind="mergesort")
        s_lks, s_ns, s_ids = [lks[j] for j in order], val_ns[order], [ids[j] for j in order]
        start = 0
        for idx in range(1, len(s_lks) + 1):
            if idx == len(s_lks) or s_lks[idx] != s_lks[idx - 1]:
                sub_ns = s_ns[start:idx]
                sub_ord = np.argsort(sub_ns, kind="mergesort")
                valid_map[s_lks[start]] = (sub_ns[sub_ord], [s_ids[start + k] for k in sub_ord])
                start = idx

    matched_rows, follow_rows, n_missing_attempt = [], [], 0
    imp_cols = zip(imp["learner_key"].tolist(), imp["id"].astype(str).tolist(), imp["arm_treat"].tolist(),
                   imp_ns.tolist(), [_extract_weak_key(w) for w in imp["weak_spot"].tolist()],
                   imp["items"].tolist() if include_secondary else [None] * len(imp),
                   imp["created_at"].tolist() if include_secondary else [None] * len(imp))
    for lk, iid, arm_t, t_ns, wk, items_v, ts_raw in imp_cols:
        if include_secondary:
            ts, l_all = pd.Timestamp(ts_raw), att_by_l.get(lk)
            followed = 0
            if l_all is not None:
                ref = l_all["started_at"].fillna(l_all["submitted_at"])
                in_7d = l_all[(ref > ts) & (ref <= ts + pd.Timedelta(days=MRT_WINDOW_DAYS))]
                followed = int((not in_7d.empty) and bool(set(in_7d["test_id"].astype(str)) & _item_test_ids(items_v)))
            follow_rows.append({"learner_key": lk, "arm_treat": arm_t, "followed": followed})
        cand = valid_map.get(lk)
        if cand is None:
            n_missing_attempt += 1
            continue
        ts_arr, id_arr = cand
        pos = int(np.searchsorted(ts_arr, t_ns, side="right"))
        if pos >= len(ts_arr) or int(ts_arr[pos]) > t_ns + win_ns:
            n_missing_attempt += 1
            continue
        matched_rows.append((lk, iid, arm_t, id_arr[pos], wk))

    ans_df, imp_df, n_missing_target = pd.DataFrame(), pd.DataFrame(), len(matched_rows)
    if matched_rows and not answers_df.empty:
        mdf = pd.DataFrame(matched_rows, columns=["learner_key", "impression_id", "arm_treat", "attempt_id", "weak_k"])
        ans_slim = answers_df[["attempt_id", "question_type", "is_correct"]].copy()
        ans_slim["attempt_id"] = ans_slim["attempt_id"].astype(str)
        merged = mdf.merge(ans_slim, on="attempt_id", how="inner")
        sub = merged[merged["weak_k"].isna() | (merged["question_type"] == merged["weak_k"])]
        if not sub.empty:
            n_missing_target = len(matched_rows) - int(sub["impression_id"].nunique())
            ans_df = sub[["learner_key", "impression_id", "arm_treat", "is_correct"]].copy()
            ans_df["is_correct"] = ans_df["is_correct"].astype(int)
            if include_secondary:
                imp_df = (ans_df.groupby(["impression_id", "learner_key", "arm_treat"], as_index=False)["is_correct"]
                          .mean().rename(columns={"is_correct": "acc"}))

    primary = _fit_gee(ans_df, "is_correct", binomial=True)
    sensitivity = _fit_gee(imp_df, "acc", binomial=False) if include_secondary else None
    secondary_follow = _fit_gee(pd.DataFrame(follow_rows), "followed", binomial=True) if include_secondary else None
    return {
        "n_impressions": int(len(imp)), "n_learners": int(imp["learner_key"].nunique()),
        "n_missing_attempt": int(n_missing_attempt), "n_missing_target_answers": int(n_missing_target),
        "srm": srm, "covariate_balance_smd": balance,
        "primary_gee_or": primary, "sensitivity_impression_gee": sensitivity, "secondary_follow_or": secondary_follow,
    }
