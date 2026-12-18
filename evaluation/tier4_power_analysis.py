"""Normal-approximation power, sample-size, and MDE calculations for Tier 4.

Reproduces reference sample sizes in research/evaluation/05_EXPERIMENTAL_DESIGN.md §5
without modifying doc 05; prints exact formulas and differences if run standalone.
"""
import math
import sys
from typing import Any

from scipy.stats import norm

DOC05_REF = {
    "ttest": {0.5: 63, 0.3: 175, 0.2: 393},
    "ancova_rho07": {0.5: 33, 0.3: 89, 0.2: 200},
    "mrt": {"decisions": 1430, "learners": 180},
}


def ttest_sample_size(d: float, alpha: float = 0.05, power: float = 0.80) -> int:
    """Two-sample t-test n per group: ceil(2 * ((z_alpha + z_beta) / d)^2)."""
    z = norm.ppf(1.0 - alpha / 2.0) + norm.ppf(power)
    return int(math.ceil(2.0 * (z / d) ** 2))


def ancova_sample_size(d: float, rho: float = 0.7, alpha: float = 0.05, power: float = 0.80) -> int:
    """ANCOVA n per group with pre-post correlation rho: ceil(n_ttest_raw * (1 - rho^2))."""
    z = norm.ppf(1.0 - alpha / 2.0) + norm.ppf(power)
    raw = 2.0 * (z / d) ** 2
    return int(math.ceil(raw * (1.0 - rho ** 2)))


def mrt_sample_size(
    p0: float = 0.60, or_val: float = 1.5, m: int = 8, icc: float = 0.1,
    alpha: float = 0.05, power: float = 0.80,
) -> dict[str, int]:
    """Decision points & learners required for 50/50 MRT with design effect 1 + (m-1)*ICC."""
    p1 = (p0 * or_val) / (1.0 - p0 + p0 * or_val)
    p_bar = 0.5 * (p0 + p1)
    z_a = norm.ppf(1.0 - alpha / 2.0)
    z_b = norm.ppf(power)
    de = 1.0 + (m - 1) * icc
    n_arm = (
        z_a * math.sqrt(2.0 * p_bar * (1.0 - p_bar))
        + z_b * math.sqrt(p0 * (1.0 - p0) + p1 * (1.0 - p1))
    ) ** 2 / ((p1 - p0) ** 2)
    decisions = int(math.ceil(2.0 * n_arm * de))
    learners = int(math.ceil(decisions / m))
    return {"decisions": decisions, "learners": learners, "design_effect": de}


def mde_ttest(n_per_arm: int, alpha: float = 0.05, power: float = 0.80) -> float:
    """Minimum detectable Cohen's d given n_per_arm in independent two-group test."""
    if n_per_arm <= 1:
        return float("inf")
    z = norm.ppf(1.0 - alpha / 2.0) + norm.ppf(power)
    return float(z * math.sqrt(2.0 / n_per_arm))


def mde_ancova(n_per_arm: int, rho: float = 0.7, alpha: float = 0.05, power: float = 0.80) -> float:
    """Minimum detectable effect size d given n_per_arm under ANCOVA with correlation rho."""
    return float(mde_ttest(n_per_arm, alpha=alpha, power=power) * math.sqrt(max(0.01, 1.0 - rho ** 2)))


def power_summary() -> dict[str, Any]:
    """Compare computed Tier 4 sample sizes against doc 05 §5 benchmarks."""
    ttest = {d: ttest_sample_size(d) for d in (0.5, 0.3, 0.2)}
    ancova = {d: ancova_sample_size(d, rho=0.7) for d in (0.5, 0.3, 0.2)}
    mrt = mrt_sample_size()
    mde_examples = {n: {"mde_ttest": round(mde_ttest(n), 3), "mde_ancova_r07": round(mde_ancova(n, 0.7), 3)}
                    for n in (10, 20, 33, 89)}
    return {"ttest": ttest, "ancova_rho07": ancova, "mrt": mrt, "doc05_ref": DOC05_REF, "mde_examples": mde_examples}


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    res = power_summary()
    print("t-test (d=0.5/0.3/0.2):", res["ttest"], "| doc05:", DOC05_REF["ttest"])
    print("ANCOVA rho=0.7 (d=0.5/0.3/0.2):", res["ancova_rho07"], "| doc05:", DOC05_REF["ancova_rho07"])
    print("MRT (p0=0.60, OR=1.5, m=8, ICC=0.1):", res["mrt"], "| doc05:", DOC05_REF["mrt"])
    print("MDE examples:", res["mde_examples"])
