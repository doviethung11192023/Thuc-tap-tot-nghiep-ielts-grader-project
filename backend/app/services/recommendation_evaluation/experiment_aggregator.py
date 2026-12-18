"""Tổng hợp trạng thái đồng thuận nghiên cứu, phân bổ nhánh và kiểm tra SRM cho Tầng 4."""
from collections import defaultdict
import math
from typing import Any


def compute_srm(n_treatment: int, n_control: int, expected_p: float = 0.5) -> dict[str, Any]:
    """Kiểm định chi-square (df=1) phát hiện lệch tỉ lệ chia nhánh (SRM), cảnh báo khi p < 0.001."""
    n_t, n_c = int(n_treatment), int(n_control)
    total = n_t + n_c
    if total == 0 or not (0.0 < expected_p < 1.0):
        return {
            "n_treatment": n_t, "n_control": n_c, "total": total,
            "expected_p": expected_p, "chi2": 0.0, "p": 1.0, "alert": False, "warning": None,
        }
    exp_t = total * expected_p
    exp_c = total * (1.0 - expected_p)
    chi2 = ((n_t - exp_t) ** 2) / exp_t + ((n_c - exp_c) ** 2) / exp_c
    # Với chi-square 1 bậc tự do: P(X^2 >= x) = erfc(sqrt(x / 2)), khớp scipy.stats.chisquare.
    p_val = math.erfc(math.sqrt(chi2 / 2.0))
    alert = bool(p_val < 0.001)
    return {
        "n_treatment": n_t, "n_control": n_c, "total": total,
        "expected_p": expected_p, "chi2": round(chi2, 4), "p": p_val,
        "alert": alert, "warning": ("random có thể lỗi, không diễn giải hiệu ứng" if alert else None),
    }


def aggregate_experiments(
    impressions: list[dict[str, Any]],
    consents: list[dict[str, Any]],
    assignments: list[dict[str, Any]],
    expected_p: float = 0.5,
) -> dict[str, Any]:
    """Tổng hợp số liệu Tầng 4 không chứa learner_id hay email."""
    withdrawn_c = sum(1 for c in consents if c.get("withdrawn_at") is not None)
    active_c = len(consents) - withdrawn_c

    imp_groups: dict[str, dict[str, int]] = defaultdict(lambda: {"treatment": 0, "control": 0})
    for row in impressions:
        arm = row.get("arm")
        if arm not in ("treatment", "control"):
            continue
        key = str(row.get("experiment_key") or "unknown")
        imp_groups[key][arm] += 1

    impressions_by_exp = [
        {
            "experiment_key": key,
            "treatment": counts["treatment"],
            "control": counts["control"],
            "total": counts["treatment"] + counts["control"],
            "srm": compute_srm(counts["treatment"], counts["control"], expected_p=expected_p),
        }
        for key, counts in sorted(imp_groups.items())
    ]

    assign_groups: dict[str, dict[str, int]] = defaultdict(lambda: {"treatment": 0, "control": 0, "withdrawn": 0, "total": 0})
    for row in assignments:
        key = str(row.get("experiment_key") or "unknown")
        assign_groups[key]["total"] += 1
        if row.get("withdrawn_at") is not None:
            assign_groups[key]["withdrawn"] += 1
        elif row.get("arm") in ("treatment", "control"):
            assign_groups[key][str(row["arm"])] += 1

    assignments_by_exp = [{"experiment_key": k, **v} for k, v in sorted(assign_groups.items())]
    return {
        "consents": {"active": active_c, "withdrawn": withdrawn_c, "total": len(consents)},
        "impressions_by_experiment": impressions_by_exp,
        "assignments_by_experiment": assignments_by_exp,
    }
