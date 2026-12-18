"""Probability metrics (AUC, log-loss, Brier, ECE) and learner-cluster bootstrap confidence intervals."""
import numpy as np
from sklearn.metrics import brier_score_loss, log_loss, roc_auc_score


def ece(y: np.ndarray, p: np.ndarray, bins: int = 10) -> float:
    """Expected calibration error with equal-width bins."""
    idx = np.minimum((p * bins).astype(int), bins - 1)
    total = 0.0
    for b in range(bins):
        m = idx == b
        if m.any():
            total += m.mean() * abs(y[m].mean() - p[m].mean())
    return float(total)


def metrics(y: np.ndarray, p: np.ndarray) -> dict:
    p = np.clip(p, 1e-6, 1 - 1e-6)
    auc = roc_auc_score(y, p) if 0 < y.mean() < 1 else float("nan")
    return {"auc": float(auc), "log_loss": float(log_loss(y, p, labels=[0, 1])),
            "brier": float(brier_score_loss(y, p)), "ece": ece(y, p)}


def cluster_bootstrap(y, preds: dict, clusters, n_boot: int = 2000, seed: int = 20261217, ref: str | None = None):
    """95% CI per model, resampling learners (clusters) with replacement; optional paired ΔAUC vs `ref`."""
    rng = np.random.default_rng(seed)
    y, clusters = np.asarray(y), np.asarray(clusters)
    uniq = np.unique(clusters)
    index = {c: np.flatnonzero(clusters == c) for c in uniq}
    samples = {name: [] for name in preds}
    deltas = {name: [] for name in preds if ref and name != ref}
    for _ in range(n_boot):
        rows = np.concatenate([index[c] for c in rng.choice(uniq, size=len(uniq), replace=True)])
        yb = y[rows]
        if yb.min() == yb.max():
            continue
        aucs = {name: roc_auc_score(yb, p[rows]) for name, p in preds.items()}
        for name, a in aucs.items():
            samples[name].append(a)
        for name in deltas:
            deltas[name].append(aucs[name] - aucs[ref])
    ci = lambda v: [float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))]  # noqa: E731
    return ({n: ci(v) for n, v in samples.items()},
            {n: {"mean": float(np.mean(v)), "ci95": ci(v), "p_le_0": float(np.mean(np.array(v) <= 0))}
             for n, v in deltas.items()})
