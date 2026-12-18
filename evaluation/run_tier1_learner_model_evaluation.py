"""Tier 1: offline evaluation of learner models on real L/R answers (temporal split, attempt-level prequential).

Usage: python run_tier1_learner_model_evaluation.py [--refresh]
Writes reports/tier1_results.json and reports/tier1_report.md. Numbers are produced only by this script.
"""
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

import learner_model_baselines as lm
import lr_response_dataset
from probability_metrics import cluster_bootstrap, metrics

HERE = Path(__file__).resolve().parent
REPORTS = HERE / "reports"
REF = "M4 Elo (production)"
SCENARIOS = {                      # name → row filter applied before splitting
    "main (blank = wrong, as production)": lambda d: d,
    "sensitivity: drop blank answers": lambda d: d[~d["is_blank"]],
    "sensitivity: drop test-looking accounts": lambda d: d[~d["looks_test_account"]],
}
SPLITS = (0.6, 0.7, 0.8)


def temporal_split(d: pd.DataFrame, frac: float):
    """Cut at the attempt submit time where `frac` of answers lie before it (whole attempts stay together)."""
    cut = d["submitted_at"].sort_values().iloc[int(frac * len(d))]
    return d[d["submitted_at"] < cut], d[d["submitted_at"] >= cut], cut


def evaluate(d: pd.DataFrame, frac: float, models: list) -> dict:
    train, test, cut = temporal_split(d, frac)
    stats = lm.item_stats(train)
    for m in models:
        m.fit(train, stats)
    preds = {m.name: [] for m in models}
    ys, clusters = [], []
    for _, att in test.groupby("attempt_key", sort=False):
        ts, learner = att["submitted_at"].iloc[0], att["learner_key"].iloc[0]
        history = d[(d["learner_key"] == learner) & (d["submitted_at"] < ts)]
        for m in models:
            preds[m.name].append(m.predict(history, att))
        ys.append(att["is_correct"].to_numpy())
        clusters += [learner] * len(att)
    y = np.concatenate(ys)
    preds = {k: np.concatenate(v) for k, v in preds.items()}
    ci, deltas = cluster_bootstrap(y, preds, clusters, ref=REF)
    return {"cut": cut.isoformat(), "n_train": len(train), "n_test": len(test),
            "test_learners": int(len(set(clusters))), "test_attempts": int(test["attempt_key"].nunique()),
            "test_learners_unseen_in_train": int(len(set(clusters) - set(train["learner_key"]))),
            "test_p_correct": float(y.mean()),
            "models": {k: {**metrics(y, p), "auc_ci95": ci[k], "delta_auc_vs_elo": deltas.get(k)}
                       for k, p in preds.items()}}


def _fmt(r: dict) -> str:
    lines = ["| Model | AUC | AUC CI95 (learner bootstrap) | Log-loss | Brier | ECE | ΔAUC vs Elo [CI95] |",
             "|---|---|---|---|---|---|---|"]
    for name, m in r["models"].items():
        d = m["delta_auc_vs_elo"]
        ds = "—" if d is None else f"{d['mean']:+.3f} [{d['ci95'][0]:+.3f}, {d['ci95'][1]:+.3f}]"
        lines.append(f"| {name} | {m['auc']:.3f} | [{m['auc_ci95'][0]:.3f}, {m['auc_ci95'][1]:.3f}] | "
                     f"{m['log_loss']:.3f} | {m['brier']:.3f} | {m['ece']:.3f} | {ds} |")
    return "\n".join(lines)


def main() -> None:
    d = lr_response_dataset.build(refresh="--refresh" in sys.argv)
    commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True, cwd=HERE).stdout.strip()
    results = {"generated_at": datetime.now(timezone.utc).isoformat(), "git_commit": commit,
               "dataset": {"answers": len(d), "learners": int(d["learner_key"].nunique()),
                           "attempts": int(d["attempt_key"].nunique()), "blank_share": float(d["is_blank"].mean())},
               "runs": {}}
    md = ["# Tier 1: kết quả đánh giá mô hình người học (tự sinh, không sửa tay)", "",
          f"Sinh lúc {results['generated_at']}, commit `{commit}`. Dữ liệu: {results['dataset']}.", ""]
    for scen, filt in SCENARIOS.items():
        for frac in SPLITS:
            models = lm.all_models() + (lm.elo_ablations() if frac == 0.7 and scen.startswith("main") else [])
            r = evaluate(filt(d).reset_index(drop=True), frac, models)
            key = f"{scen} | split {frac}"
            results["runs"][key] = r
            md += [f"## {key}", "",
                   f"Mốc cắt {r['cut']}; train {r['n_train']} câu, test {r['n_test']} câu / "
                   f"{r['test_attempts']} bài / {r['test_learners']} learner "
                   f"({r['test_learners_unseen_in_train']} learner mới); tỉ lệ đúng test {r['test_p_correct']:.3f}.", "",
                   _fmt(r), ""]
            print(key, "done")
    REPORTS.mkdir(exist_ok=True)
    (REPORTS / "tier1_results.json").write_text(json.dumps(results, indent=1), encoding="utf-8")
    (REPORTS / "tier1_report.md").write_text("\n".join(md), encoding="utf-8")


if __name__ == "__main__":
    main()
