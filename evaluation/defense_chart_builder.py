"""Matplotlib chart generator for the 6-slide evaluation defense deck.

Reads JSON outputs from Tier 1, simulated verification, and Tier 2 without
hardcoding values, saving 4 PNG charts styled cleanly for 16:9 PowerPoint slides.
"""
from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

plt.rcParams["font.sans-serif"] = ["DejaVu Sans", "Arial"]
plt.rcParams["axes.unicode_minus"] = False

METHODS = ("engine_a", "engine_b", "b1")
METHOD_LABELS = {
    "engine_a": "Engine A – Bước tiếp theo",
    "engine_b": "Engine B – Lộ trình cá nhân",
    "b1": "B1 – Giáo trình chung",
}
METHOD_SHORT = {
    "engine_a": "Engine A\nBước tiếp theo",
    "engine_b": "Engine B\nLộ trình cá nhân",
    "b1": "B1\nGiáo trình chung",
}
METHOD_COLORS = {"engine_a": "#2563EB", "engine_b": "#059669", "b1": "#6B7280"}
CRITERIA = ("relevance", "personalization", "progression", "completeness", "feasibility", "goal_alignment")
CRITERIA_VI = {
    "relevance": "Phù hợp",
    "personalization": "Cá nhân hoá",
    "progression": "Trình tự",
    "completeness": "Đầy đủ",
    "feasibility": "Khả thi",
    "goal_alignment": "Hướng mục tiêu",
}


def fmt_vn(val: float, decimals: int = 2, signed: bool = False) -> str:
    """Format number with Vietnamese decimal comma and Unicode minus sign."""
    spec = f"+.{decimals}f" if signed else f".{decimals}f"
    return format(val, spec).replace(".", ",").replace("-", "−")


def fmt_p(p: float) -> str:
    """Format p-value cleanly: p < 0,001 for tiny values, 4 decimals <0.01, else 3."""
    if p < 0.001:
        return "p < 0,001"
    if p < 0.01:
        return f"p = {fmt_vn(p, 4)}"
    return f"p = {fmt_vn(p, 3)}"


def build_tier2_composite_chart(tier2: dict[str, Any], out_path: Path) -> None:
    """Bar chart of mean composite (6 criteria) with +-1 SD error bars."""
    means = [tier2["descriptive"][m]["composite"]["mean"] for m in METHODS]
    sds = [tier2["descriptive"][m]["composite"]["sd"] for m in METHODS]
    labels = [METHOD_SHORT[m] for m in METHODS]
    colors = [METHOD_COLORS[m] for m in METHODS]

    fig, ax = plt.subplots(figsize=(6.0, 4.2), dpi=200)
    x = np.arange(len(METHODS))
    bars = ax.bar(x, means, yerr=sds, capsize=6, color=colors, width=0.52,
                  error_kw={"elinewidth": 1.6, "ecolor": "#1F2937"}, alpha=0.92)
    ax.set_xticks(x, labels, fontsize=10.5)
    ax.set_ylim(0, 5.4)
    ax.set_ylabel("Điểm composite (1–5)", fontsize=10.5)
    ax.set_title("Điểm trung bình tổng hợp (N = 20 hồ sơ)\nThanh sai số: ±1 SD", fontsize=11.5, fontweight="bold")
    ax.grid(axis="y", linestyle="--", alpha=0.35)
    ax.spines[["top", "right"]].set_visible(False)
    for bar, mean, sd in zip(bars, means, sds):
        ax.text(bar.get_x() + bar.get_width() / 2, mean + sd + 0.14,
                f"{fmt_vn(mean)} (±{fmt_vn(sd)})", ha="center", va="bottom", fontsize=10, fontweight="bold")
    fig.tight_layout()
    fig.savefig(out_path, dpi=200)
    plt.close(fig)


def build_tier2_best_choice_chart(tier2: dict[str, Any], out_path: Path) -> None:
    """Bar chart of best-choice counts vs 1/3 random chance reference line."""
    counts = [tier2["best_choice"][m]["count"] for m in METHODS]
    n_total = tier2["best_choice"]["engine_a"]["n"]
    chance = n_total / 3.0
    fig, ax = plt.subplots(figsize=(5.6, 4.2), dpi=200)
    x = np.arange(len(METHODS))
    bars = ax.bar(x, counts, color=[METHOD_COLORS[m] for m in METHODS], width=0.52, alpha=0.92)
    ax.axhline(chance, color="#DC2626", linestyle="--", linewidth=1.6,
               label=f"Ngẫu nhiên 1/3 ({fmt_vn(chance)}/{n_total})")
    ax.set_xticks(x, [METHOD_SHORT[m] for m in METHODS], fontsize=10.5)
    ax.set_ylim(0, max(max(counts) + 3, 15))
    ax.set_ylabel("Số lần được chọn tốt nhất", fontsize=10.5)
    ax.set_title(f"Lựa chọn tốt nhất ({n_total} hồ sơ chính)", fontsize=11.5, fontweight="bold")
    ax.legend(loc="upper right", frameon=False, fontsize=9.5)
    ax.grid(axis="y", linestyle="--", alpha=0.35)
    ax.spines[["top", "right"]].set_visible(False)
    for bar, cnt in zip(bars, counts):
        pct = round(cnt / n_total * 100) if n_total else 0
        ax.text(bar.get_x() + bar.get_width() / 2, cnt + 0.35,
                f"{cnt}/{n_total} ({pct}%)", ha="center", va="bottom", fontsize=10, fontweight="bold")
    fig.tight_layout()
    fig.savefig(out_path, dpi=200)
    plt.close(fig)


def build_tier2_criteria_chart(tier2: dict[str, Any], out_path: Path) -> None:
    """Grouped bar chart across all 6 evaluation criteria x 3 methods."""
    fig, ax = plt.subplots(figsize=(8.0, 4.6), dpi=200)
    x = np.arange(len(CRITERIA))
    width = 0.25
    for idx, m in enumerate(METHODS):
        vals = [tier2["descriptive"][m][c]["mean"] for c in CRITERIA]
        bars = ax.bar(x + (idx - 1) * width, vals, width, label=METHOD_LABELS[m], color=METHOD_COLORS[m], alpha=0.92)
        for bar, v in zip(bars, vals):
            ax.text(bar.get_x() + bar.get_width() / 2, v + 0.08, fmt_vn(v), ha="center", va="bottom", fontsize=7.8)
    ax.set_xticks(x, [CRITERIA_VI[c] for c in CRITERIA], fontsize=10)
    ax.set_ylim(0, 5.4)
    ax.set_ylabel("Điểm trung bình (1–5)", fontsize=10.5)
    ax.set_title("Điểm trung bình 6 tiêu chí theo phương pháp (N = 20)", fontsize=11.5, fontweight="bold", pad=26)
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.01), ncol=3, frameon=False, fontsize=8.5)
    ax.grid(axis="y", linestyle="--", alpha=0.35)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(out_path, dpi=200)
    plt.close(fig)


def build_tier1_sim_vs_real_chart(sim: dict[str, Any], tier1: dict[str, Any], out_path: Path) -> None:
    """Side-by-side horizontal AUC comparison on simulated and real test data."""
    sim_models = sim["pipeline_check"]["models"]
    real_run = tier1["runs"]["main (blank = wrong, as production) | split 0.7"]
    real_models = real_run["models"]
    short_names = {
        "ORACLE (true theta, b)": "Oracle (lý thuyết)",
        "M0 global mean": "M0 TB toàn cục",
        "M1 item difficulty": "M1 Độ khó câu",
        "M2 learner accuracy": "M2 Tỉ lệ learner",
        "M3 EWMA by type (Engine B)": "M3 EWMA (Engine B)",
        "M4 Elo (production)": "M4 Elo (production)",
        "M5 logistic (PFA-like)": "M5 Logistic (PFA)",
        "M6 decision tree": "M6 Decision Tree",
        "M7 naive Bayes": "M7 Naive Bayes",
    }

    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.5), dpi=200)
    panels = [
        (axes[0], sim_models, "MÔ PHỎNG\n(60 learner ảo – kiểm chứng pipeline)", "#2563EB"),
        (axes[1], {k: v for k, v in real_models.items() if k.startswith("M")},
         f"DỮ LIỆU THẬT (split 0,7; n={real_run['test_learners']} learner)\n(chủ yếu tài khoản test – chỉ minh hoạ)", "#0D9488"),
    ]
    for ax, models, title, base_col in panels:
        keys = list(models.keys())
        aucs = [models[k]["auc"] for k in keys]
        cis = [models[k]["auc_ci95"] for k in keys]
        y = np.arange(len(keys))
        cols = ["#D97706" if k.startswith("M4") else ("#059669" if k.startswith("M5") else base_col) for k in keys]
        xerr = np.array([[max(0.0, a - c[0]) for a, c in zip(aucs, cis)],
                         [max(0.0, c[1] - a) for a, c in zip(aucs, cis)]])
        ax.barh(y, aucs, xerr=xerr, color=cols, alpha=0.9, capsize=3, height=0.62, error_kw={"elinewidth": 1.1})
        ax.axvline(0.5, color="#9CA3AF", linestyle="--", linewidth=1.1)
        ax.set_yticks(y, [short_names.get(k, k) for k in keys], fontsize=9)
        ax.invert_yaxis()
        ax.set_xlim(0.2, 1.08)
        ax.set_xlabel("AUC [CI 95%]", fontsize=9.5)
        ax.set_title(title, fontsize=10.5, fontweight="bold")
        ax.grid(axis="x", linestyle="--", alpha=0.3)
        ax.spines[["top", "right"]].set_visible(False)
        for yi, a in enumerate(aucs):
            ax.text(min(1.02, cis[yi][1] + 0.015), yi, fmt_vn(a, 3), va="center", fontsize=8.5, fontweight="bold")
    fig.tight_layout()
    fig.savefig(out_path, dpi=200)
    plt.close(fig)


def generate_all_charts(tier1: dict[str, Any], sim: dict[str, Any], tier2: dict[str, Any], out_dir: Path) -> dict[str, Path]:
    """Generate all 4 PNG charts into out_dir and return path mapping."""
    out_dir.mkdir(parents=True, exist_ok=True)
    paths = {
        "composite": out_dir / "chart_tier2_composite.png",
        "best_choice": out_dir / "chart_tier2_best_choice.png",
        "criteria": out_dir / "chart_tier2_criteria.png",
        "tier1": out_dir / "chart_tier1_sim_vs_real.png",
    }
    build_tier2_composite_chart(tier2, paths["composite"])
    build_tier2_best_choice_chart(tier2, paths["best_choice"])
    build_tier2_criteria_chart(tier2, paths["criteria"])
    build_tier1_sim_vs_real_chart(sim, tier1, paths["tier1"])
    return paths
