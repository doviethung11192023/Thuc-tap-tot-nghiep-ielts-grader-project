"""Statistical tests and effect sizes for Tier 2 blind vignette evaluation.

Implements Friedman + Kendall's W, Wilcoxon signed-rank (Pratt), Holm-Bonferroni
adjustment, matched-pairs rank-biserial r, percentile bootstrap CIs, Wilson binomial
CIs, and two-way absolute-agreement ICC(A,1) from ANOVA mean squares.
"""
import math
from typing import Any

import numpy as np
from scipy import stats


def holm_adjust(p_values: list[float]) -> list[float]:
    """Step-down Holm-Bonferroni correction preserving input order."""
    n = len(p_values)
    if n == 0:
        return []
    order = sorted(range(n), key=lambda i: p_values[i])
    adjusted = [1.0] * n
    prev = 0.0
    for k, idx in enumerate(order):
        val = min(1.0, (n - k) * float(p_values[idx]))
        prev = max(prev, val)
        adjusted[idx] = prev
    return adjusted


def rank_biserial_matched(x: np.ndarray, y: np.ndarray) -> float:
    """Matched-pairs rank-biserial r = (sum R+ - sum R-) / (sum R+ + sum R-)."""
    diffs = np.asarray(x, dtype=float) - np.asarray(y, dtype=float)
    nz = diffs[diffs != 0.0]
    if len(nz) == 0:
        return 0.0
    ranks = stats.rankdata(np.abs(nz), method="average")
    r_plus = float(ranks[nz > 0.0].sum())
    r_minus = float(ranks[nz < 0.0].sum())
    total = r_plus + r_minus
    return float((r_plus - r_minus) / total) if total > 0 else 0.0


def wilcoxon_pair(x: np.ndarray, y: np.ndarray) -> dict[str, float]:
    """Two-sided Wilcoxon signed-rank test (zero_method='pratt') with safe all-zero tie handling."""
    xa, ya = np.asarray(x, dtype=float), np.asarray(y, dtype=float)
    if np.all(xa == ya):
        return {"stat": 0.0, "p": 1.0, "r": 0.0}
    res = stats.wilcoxon(xa, ya, zero_method="pratt", alternative="two-sided")
    return {"stat": float(res.statistic), "p": float(res.pvalue), "r": rank_biserial_matched(xa, ya)}


def friedman_with_kendall_w(a: np.ndarray, b: np.ndarray, c: np.ndarray) -> dict[str, float]:
    """Friedman chi-square across 3 related methods and Kendall's W = chi2 / (n * (k - 1))."""
    mat = np.column_stack([a, b, c])
    if np.all(np.ptp(mat, axis=1) == 0.0):
        return {"chi2": 0.0, "p": 1.0, "kendall_w": 0.0}
    chi2, p = stats.friedmanchisquare(a, b, c)
    if math.isnan(float(chi2)):
        return {"chi2": 0.0, "p": 1.0, "kendall_w": 0.0}
    return {"chi2": float(chi2), "p": float(p), "kendall_w": float(chi2 / (len(a) * 2))}


def bootstrap_diff_ci(x: np.ndarray, y: np.ndarray, n_boot: int = 5000, seed: int = 20261218) -> dict[str, float]:
    """Percentile 95% bootstrap CI for mean paired difference (x - y) across scenarios."""
    d = np.asarray(x, dtype=float) - np.asarray(y, dtype=float)
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(d), size=(n_boot, len(d)))
    boot_means = d[idx].mean(axis=1)
    lo, hi = np.percentile(boot_means, [2.5, 97.5])
    return {"mean_diff": float(d.mean()), "ci_low": float(lo), "ci_high": float(hi)}


def wilson_ci(k: int, n: int, z: float = 1.959963984540054) -> tuple[float, float]:
    """95% Wilson score interval for binomial proportion k / n."""
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    denom = 1.0 + z * z / n
    center = (p + z * z / (2.0 * n)) / denom
    half = (z * math.sqrt((p * (1.0 - p) + z * z / (4.0 * n)) / n)) / denom
    return (max(0.0, center - half), min(1.0, center + half))


def binomial_choice_test(k: int, n: int, p0: float = 1.0 / 3.0) -> dict[str, Any]:
    """Exact two-sided binomial test of selection rate k / n vs chance p0 = 1/3."""
    lo, hi = wilson_ci(k, n)
    p_val = float(stats.binomtest(k, n, p0, alternative="two-sided").pvalue) if n > 0 else 1.0
    return {"count": int(k), "n": int(n), "rate": (k / n if n else 0.0), "ci_low": lo, "ci_high": hi, "p": p_val}


def icc_a1(x: np.ndarray, y: np.ndarray) -> float:
    """Two-way absolute-agreement single-measure ICC(A,1) from ANOVA mean squares (k=2)."""
    xa, ya = np.asarray(x, dtype=float), np.asarray(y, dtype=float)
    n = len(xa)
    if n < 2:
        return 1.0 if np.allclose(xa, ya) else 0.0
    if np.allclose(xa, ya):
        return 1.0
    mat = np.column_stack([xa, ya])
    k = 2
    grand = mat.mean()
    row_means = mat.mean(axis=1)
    col_means = mat.mean(axis=0)
    ssr = k * float(np.sum((row_means - grand) ** 2))
    ssc = n * float(np.sum((col_means - grand) ** 2))
    sst = float(np.sum((mat - grand) ** 2))
    sse = max(0.0, sst - ssr - ssc)
    msr = ssr / (n - 1)
    msc = ssc / (k - 1)
    mse = sse / ((n - 1) * (k - 1))
    denom = msr + (k - 1) * mse + k * (msc - mse) / n
    return float((msr - mse) / denom) if denom > 0 else 0.0


def koo_li_label(icc_val: float) -> str:
    """Interpret ICC magnitude per Koo & Li (2016)."""
    if icc_val < 0.5:
        return "kém"
    if icc_val < 0.75:
        return "trung bình"
    if icc_val <= 0.9:
        return "tốt"
    return "rất tốt"


def icc_a1_bootstrap_ci(x: np.ndarray, y: np.ndarray, n_boot: int = 5000, seed: int = 20261218) -> dict[str, Any]:
    """Point ICC(A,1), percentile 95% bootstrap CI over subjects, and Koo & Li label."""
    xa, ya = np.asarray(x, dtype=float), np.asarray(y, dtype=float)
    est = icc_a1(xa, ya)
    rng = np.random.default_rng(seed)
    vals = []
    for _ in range(n_boot):
        idx = rng.integers(0, len(xa), size=len(xa))
        vals.append(icc_a1(xa[idx], ya[idx]))
    lo, hi = np.percentile(vals, [2.5, 97.5])
    return {"icc": est, "ci_low": float(lo), "ci_high": float(hi), "interpretation": koo_li_label(est)}


def describe_array(vals: np.ndarray) -> dict[str, float]:
    """Descriptive summary (mean, median, sd, min, max) for a 1-D rating array."""
    arr = np.asarray(vals, dtype=float)
    sd = float(np.std(arr, ddof=1)) if len(arr) > 1 else 0.0
    return {"mean": float(arr.mean()), "median": float(np.median(arr)), "sd": sd,
            "min": float(arr.min()), "max": float(arr.max())}
