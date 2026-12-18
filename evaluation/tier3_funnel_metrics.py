"""Tier 3 recommendation funnel metrics with learner-cluster bootstrap 95% CIs.

Computes start_and_keep_rate_24h (with start_rate_24h alias), resumed_share, valid_completion
(aligned with BR-38 MIN_NON_EMPTY=5 for L/R), follow_rate_7d, retention_7d, and rank_position.
"""
from typing import Any

import numpy as np
import pandas as pd

SEED = 20261218
CAUSAL_NOTE = "so sánh giữa arm chỉ có nghĩa nhân quả khi arm được random (Tầng 4)"


def cluster_bootstrap_rate(values: np.ndarray, clusters: np.ndarray, n_boot: int = 5000, seed: int = SEED) -> dict[str, float]:
    """Mean rate and 95% percentile bootstrap CI resampling learners (clusters)."""
    vals, cl = np.asarray(values, dtype=float), np.asarray(clusters)
    n = len(vals)
    if n == 0:
        return {"rate": 0.0, "ci_low": 0.0, "ci_high": 0.0, "n": 0, "n_learners": 0}
    uniq, inv = np.unique(cl, return_inverse=True)
    sums = np.bincount(inv, weights=vals)
    cnts = np.bincount(inv).astype(float)
    n_cl = len(uniq)
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, n_cl, size=(n_boot, n_cl))
    boot_rates = sums[idx].sum(axis=1) / np.maximum(1.0, cnts[idx].sum(axis=1))
    lo, hi = np.percentile(boot_rates, [2.5, 97.5])
    return {"rate": float(vals.mean()), "ci_low": float(lo), "ci_high": float(hi),
            "n": int(n), "n_learners": int(n_cl)}


def _item_test_ids(items_val: Any) -> set[str]:
    if not isinstance(items_val, list):
        return set()
    return {str(it["test_id"]) for it in items_val if isinstance(it, dict) and it.get("test_id")}


def _attempt_valid_completed(att: pd.Series) -> bool:
    if att.get("status") != "scored":
        return False
    if str(att.get("skill") or "").lower() in ("listening", "reading") and "is_valid_lr" in att:
        return bool(att["is_valid_lr"])
    return True


def _compute_subset(imp_df: pd.DataFrame, att_df: pd.DataFrame, n_boot: int) -> dict[str, Any]:
    if imp_df.empty:
        empty = {"rate": 0.0, "ci_low": 0.0, "ci_high": 0.0, "n": 0, "n_learners": 0}
        return {"n_impressions": 0, "n_learners": 0,
                "start_and_keep_rate_24h": empty, "start_rate_24h": empty,
                "resumed_share": {"rate": 0.0, "n_resumed": 0, "n_attributed": 0},
                "valid_completion": empty, "follow_rate_7d": empty, "retention_7d": empty,
                "rank_position": {"1": 0, "2": 0, "3": 0, "other": 0}}

    att_by_imp = {}
    if not att_df.empty and "rec_impression_id" in att_df.columns:
        linked = att_df[att_df["rec_impression_id"].notna()]
        for iid, grp in linked.groupby("rec_impression_id"):
            att_by_imp[str(iid)] = grp
    att_by_learner = {lk: grp for lk, grp in att_df.groupby("learner_key")} if not att_df.empty else {}
    has_attr_col = not att_df.empty and "rec_attributed_at" in att_df.columns

    starts, follows, retentions = [], [], []
    imp_clusters = imp_df["learner_key"].to_numpy()
    for row in imp_df.itertuples(index=False):
        iid, lk, ts = str(row.id), row.learner_key, pd.Timestamp(row.created_at)
        t24, t7d = ts + pd.Timedelta(hours=24), ts + pd.Timedelta(days=7)

        linked = att_by_imp.get(iid)
        if linked is not None:
            attr_ts = linked["rec_attributed_at"].fillna(linked["started_at"]) if has_attr_col else linked["started_at"]
            started = bool(((attr_ts >= ts) & (attr_ts <= t24)).any())
        else:
            started = False
        starts.append(1.0 if started else 0.0)

        l_atts = att_by_learner.get(lk)
        if l_atts is not None:
            base_ts = l_atts["rec_attributed_at"].fillna(l_atts["started_at"]) if has_attr_col else l_atts["started_at"]
            # Thời điểm hoạt động cho follow/retention: ưu tiên submitted_at nếu có và sau ts,
            # giúp bài practice dở cũ được nộp lại trong 7 ngày vẫn được tính là làm theo.
            sub_after = l_atts["submitted_at"].where(l_atts["submitted_at"] > ts)
            ref_ts = sub_after.fillna(base_ts)
            in_7d = l_atts[(ref_ts > ts) & (ref_ts <= t7d)]
            retentions.append(1.0 if not in_7d.empty else 0.0)
            disp_tids = _item_test_ids(row.items)
            follows.append(1.0 if (not in_7d.empty and bool(set(in_7d["test_id"].astype(str)) & disp_tids)) else 0.0)
        else:
            retentions.append(0.0)
            follows.append(0.0)

    imp_ids = set(imp_df["id"].astype(str))
    rec_atts = att_df[att_df["rec_impression_id"].astype(str).isin(imp_ids)] if not att_df.empty else pd.DataFrame()
    if not rec_atts.empty:
        comp_vals = np.array([1.0 if _attempt_valid_completed(r) else 0.0 for _, r in rec_atts.iterrows()])
        valid_comp = cluster_bootstrap_rate(comp_vals, rec_atts["learner_key"].to_numpy(), n_boot=n_boot)
        ranks = rec_atts["rec_rank"].dropna().astype(int).tolist()
        rank_dist = {"1": ranks.count(1), "2": ranks.count(2), "3": ranks.count(3),
                     "other": sum(1 for r in ranks if r not in (1, 2, 3))}
        imp_ts_map = dict(zip(imp_df["id"].astype(str), imp_df["created_at"]))
        mapped_ts = pd.to_datetime(rec_atts["rec_impression_id"].astype(str).map(imp_ts_map), utc=True)
        n_resumed = int((rec_atts["started_at"] < mapped_ts).sum())
        n_attr = int(len(rec_atts))
        resumed_share = {"rate": float(n_resumed / n_attr), "n_resumed": n_resumed, "n_attributed": n_attr}
    else:
        valid_comp = {"rate": 0.0, "ci_low": 0.0, "ci_high": 0.0, "n": 0, "n_learners": 0}
        rank_dist = {"1": 0, "2": 0, "3": 0, "other": 0}
        resumed_share = {"rate": 0.0, "n_resumed": 0, "n_attributed": 0}

    start_keep = cluster_bootstrap_rate(np.array(starts), imp_clusters, n_boot=n_boot)
    return {
        "n_impressions": int(len(imp_df)),
        "n_learners": int(imp_df["learner_key"].nunique()),
        "start_and_keep_rate_24h": start_keep,
        "start_rate_24h": start_keep,  # Giữ khoá cũ làm alias tương thích ngược.
        "resumed_share": resumed_share,
        "valid_completion": valid_comp,
        "follow_rate_7d": cluster_bootstrap_rate(np.array(follows), imp_clusters, n_boot=n_boot),
        "retention_7d": cluster_bootstrap_rate(np.array(retentions), imp_clusters, n_boot=n_boot),
        "rank_position": rank_dist,
    }


def compute_tier3_funnel(impressions_df: pd.DataFrame, attempts_df: pd.DataFrame, n_boot: int = 5000) -> dict[str, Any]:
    """Compute overall, per-engine, and per-arm funnel metrics with causal warning note."""
    imp = impressions_df.copy()
    att = attempts_df.copy()
    if not imp.empty:
        imp["created_at"] = pd.to_datetime(imp["created_at"], utc=True)
    if not att.empty:
        for col in ("started_at", "submitted_at", "rec_attributed_at"):
            if col in att.columns:
                att[col] = pd.to_datetime(att[col], utc=True)

    by_engine = {str(eng): _compute_subset(grp, att, n_boot) for eng, grp in imp.groupby("engine")} if not imp.empty else {}
    by_arm = {}
    if not imp.empty and "arm" in imp.columns and imp["arm"].notna().any():
        for arm_val, grp in imp[imp["arm"].notna()].groupby("arm"):
            by_arm[str(arm_val)] = _compute_subset(grp, att, n_boot)

    return {
        "overall": _compute_subset(imp, att, n_boot),
        "by_engine": by_engine,
        "by_arm": by_arm,
        "note": CAUSAL_NOTE,
    }
