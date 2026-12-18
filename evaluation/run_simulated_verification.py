"""SIMULATED data — technical verification only, never evidence of effectiveness with real learners.

1. Pipeline check: on Rasch-generated data with known theta/b, an oracle model must win and Elo must beat
   non-personalized baselines; otherwise the Tier 1 pipeline is wrong.
2. Weak-type recovery: how often the production Elo (vs raw accuracy) finds the true weakest question type
   after k answers per type — tests the MIN_TYPE_ANSWERS = 6 threshold under the model's own assumptions.
"""
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd

import learner_model_baselines as lm
from run_tier1_learner_model_evaluation import evaluate, _fmt

SEED = 20261217
TYPES = ["completion", "matching", "multiple_choice", "true_false_not_given"]
OUT = Path(__file__).resolve().parent / "reports"


def simulate(n_learners=60, n_items=400, attempts=10, q_per_attempt=13, rng=None) -> tuple[pd.DataFrame, dict]:
    rng = rng or np.random.default_rng(SEED)
    items = pd.DataFrame({"question_id": [f"q{i}" for i in range(n_items)],
                          "question_type": rng.choice(TYPES, n_items), "b": rng.normal(-0.4, 1.0, n_items)})
    theta = {}
    rows, t0 = [], pd.Timestamp("2026-10-01", tz="UTC")
    for u in range(n_learners):
        base = rng.normal(0, 1)
        for t in TYPES:
            theta[(f"u{u}", t)] = base + rng.normal(0, 0.8)
        for a in range(attempts):
            ts = t0 + pd.Timedelta(days=int(rng.integers(0, 60)), minutes=u)
            for n, it in enumerate(items.sample(q_per_attempt, random_state=int(rng.integers(1e9))).itertuples()):
                p = 1 / (1 + math.exp(-(theta[(f"u{u}", it.question_type)] - it.b)))
                rows.append({"learner_key": f"u{u}", "attempt_key": f"u{u}a{a}", "submitted_at": ts, "skill": "reading",
                             "question_id": it.question_id, "question_number": n + 1, "question_type": it.question_type,
                             "is_correct": int(rng.random() < p), "is_blank": False, "looks_test_account": False})
    d = pd.DataFrame(rows).sort_values(["submitted_at", "attempt_key", "question_number"]).reset_index(drop=True)
    return d, {"theta": theta, "b": dict(zip(items["question_id"], items["b"]))}


class Oracle:
    name = "ORACLE (true theta, b)"

    def __init__(self, truth):
        self.truth = truth

    def fit(self, train, stats):
        pass

    def predict(self, history, rows):
        learner = rows["learner_key"].iloc[0]
        return np.array([1 / (1 + math.exp(-(self.truth["theta"][(learner, t)] - self.truth["b"][q])))
                         for t, q in zip(rows["question_type"], rows["question_id"])])


def weak_type_recovery(rng, ks=(3, 6, 10, 20, 40), n_learners=200) -> dict:
    """Top-1 accuracy of identifying the true weakest type after k answers per type (chance = 25%)."""
    b_items = rng.normal(-0.4, 1.0, 2000)
    out = {}
    for k in ks:
        hit_elo = hit_raw = 0
        for _ in range(n_learners):
            base = rng.normal(0, 1)
            th = {t: base + rng.normal(0, 0.8) for t in TYPES}
            answers, qb = [], {}
            for i in range(k):
                for t in TYPES:
                    b = float(rng.choice(b_items))
                    qid = f"{t}{i}"
                    qb[qid] = b
                    answers.append({"skill": "reading", "question_type": t, "question_id": qid,
                                    "is_correct": bool(rng.random() < 1 / (1 + math.exp(-(th[t] - b))))})
            true_weak = min(th, key=th.get)
            ab = lm.elo.replay_abilities(answers, qb)
            hit_elo += min(TYPES, key=lambda t: ab[("reading", t)]["theta"]) == true_weak
            acc = {t: np.mean([a["is_correct"] for a in answers if a["question_type"] == t]) for t in TYPES}
            hit_raw += min(TYPES, key=lambda t: (acc[t], rng.random())) == true_weak
        out[k] = {"elo_top1": hit_elo / n_learners, "raw_accuracy_top1": hit_raw / n_learners}
    return out


def main() -> None:
    rng = np.random.default_rng(SEED)
    d, truth = simulate(rng=rng)
    r = evaluate(d, 0.7, [Oracle(truth)] + lm.all_models())
    rec = weak_type_recovery(np.random.default_rng(SEED + 1))
    OUT.mkdir(exist_ok=True)
    (OUT / "simulated_verification.json").write_text(json.dumps({"pipeline_check": r, "weak_type_recovery": rec},
                                                                indent=1, default=str), encoding="utf-8")
    md = ["# SIMULATED — kiểm chứng kỹ thuật, KHÔNG phải bằng chứng hiệu quả với người thật", "",
          "## 1. Kiểm tra pipeline (dữ liệu Rasch, 60 learner ảo, split 0.7)", "", _fmt(r), "",
          "## 2. Tìm đúng dạng câu yếu nhất (4 dạng, ngẫu nhiên = 25%)", "",
          "| Số câu mỗi dạng | Elo production | Tỉ lệ đúng thô |", "|---|---|---|"]
    md += [f"| {k} | {v['elo_top1']:.0%} | {v['raw_accuracy_top1']:.0%} |" for k, v in rec.items()]
    (OUT / "simulated_verification.md").write_text("\n".join(md), encoding="utf-8")
    print("written", OUT / "simulated_verification.md")


if __name__ == "__main__":
    main()
