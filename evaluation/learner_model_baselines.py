"""Learner models compared in Tier 1 (predict P(correct) for each question of an upcoming attempt).

Every model only sees (a) item statistics from the TRAIN period and (b) the learner's answers submitted
before the attempt being predicted. All questions of one attempt are predicted with the same pre-attempt
state, because a learner submits the whole attempt at once.

The Elo model calls the production functions in backend/app/services/learner_journey directly.
"""
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.naive_bayes import GaussianNB
from sklearn.tree import DecisionTreeClassifier

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))
from app.services.learner_journey import question_ability_elo_model as elo  # noqa: E402
from app.services.learner_journey.journey_constants import (  # noqa: E402
    AVERAGE_DIFFICULTY, PRIOR_CORRECT_RATE, PRIOR_WEIGHT,
)

QTYPES = ["completion", "matching", "multiple_choice", "true_false_not_given", "short_answer"]


def item_stats(train: pd.DataFrame) -> dict[str, tuple[int, int]]:
    g = train.groupby("question_id")["is_correct"].agg(["sum", "size"])
    return {q: (int(r["sum"]), int(r["size"])) for q, r in g.iterrows()}


def difficulty_from(stats: dict, prior_weight: float = PRIOR_WEIGHT) -> dict[str, float]:
    out = {}
    for q, (c, n) in stats.items():
        p = (c + prior_weight * PRIOR_CORRECT_RATE) / (n + prior_weight)
        p = min(max(p, 0.02), 0.98)          # only matters when prior_weight = 0
        out[q] = -math.log(p / (1 - p))
    return out


def _sigmoid(x: float) -> float:
    return 1.0 / (1.0 + math.exp(-x))


class GlobalMean:                              # M0: no personalization, no item info
    name = "M0 global mean"

    def fit(self, train, stats):
        self.p = float(train["is_correct"].mean())

    def predict(self, history, rows):
        return np.full(len(rows), self.p)


class ItemDifficulty:                          # M1: no personalization, knows item difficulty
    name = "M1 item difficulty"

    def fit(self, train, stats):
        self.b = difficulty_from(stats)

    def predict(self, history, rows):
        return np.array([_sigmoid(-self.b.get(q, AVERAGE_DIFFICULTY)) for q in rows["question_id"]])


class LearnerAccuracy:                         # M2: personalized, ignores item difficulty
    name = "M2 learner accuracy"

    def fit(self, train, stats):
        self.prior = float(train["is_correct"].mean())

    def predict(self, history, rows):
        p = (history["is_correct"].sum() + 5 * self.prior) / (len(history) + 5)
        return np.full(len(rows), p)


class EwmaTypeAccuracy:                        # M3: Engine B style EWMA (alpha 0.7, last 8 attempts)
    name = "M3 EWMA by type (Engine B)"

    def fit(self, train, stats):
        self.prior = float(train["is_correct"].mean())

    def predict(self, history, rows):
        out = []
        for skill, qtype in zip(rows["skill"], rows["question_type"]):
            h = history[(history["skill"] == skill) & (history["question_type"] == qtype)]
            if h.empty:
                out.append(self.prior)
                continue
            per_att = h.groupby("attempt_key").agg(acc=("is_correct", "mean"), ts=("submitted_at", "max"))
            accs = per_att.sort_values("ts", ascending=False)["acc"].to_numpy()[:8]
            w = 0.7 ** np.arange(len(accs))
            out.append(float((w * accs).sum() / w.sum()))
        return np.array(out)


class ProductionElo:                           # M4: production Elo (replay_abilities) + variants for ablation
    def __init__(self, name="M4 Elo (production)", use_difficulty=True, prior_weight=PRIOR_WEIGHT,
                 fixed_k=None, recency=True):
        self.name, self.use_difficulty, self.prior_weight = name, use_difficulty, prior_weight
        self.fixed_k, self.recency = fixed_k, recency

    def fit(self, train, stats):
        self.b = difficulty_from(stats, self.prior_weight) if self.use_difficulty else {}

    def predict(self, history, rows):
        answers = [{"skill": s, "question_type": t, "question_id": q, "is_correct": bool(c),
                    "submitted_at": ts.isoformat() if self.recency else None}
                   for s, t, q, c, ts in history[["skill", "question_type", "question_id", "is_correct",
                                                  "submitted_at"]].itertuples(index=False)]
        saved = (elo.K_BASE, elo.K_MIN)
        if self.fixed_k is not None:
            elo.K_BASE = elo.K_MIN = self.fixed_k
        try:
            ab = elo.replay_abilities(answers, self.b)
        finally:
            elo.K_BASE, elo.K_MIN = saved
        return np.array([elo.sigmoid(ab.get((s, t), {}).get("theta", 0.0) - self.b.get(q, AVERAGE_DIFFICULTY))
                         for s, t, q in zip(rows["skill"], rows["question_type"], rows["question_id"])])


def features(history: pd.DataFrame, rows: pd.DataFrame, b: dict, prior: float) -> np.ndarray:
    """PFA-style features using only the past: item difficulty, prior successes/failures by type, overall."""
    n_all, c_all = len(history), history["is_correct"].sum()
    by_type = history.groupby(["skill", "question_type"])["is_correct"].agg(["sum", "size"])
    feats = []
    for s, t, q in zip(rows["skill"], rows["question_type"], rows["question_id"]):
        c, n = (by_type.loc[(s, t)].tolist() if (s, t) in by_type.index else (0, 0))
        feats.append([b.get(q, AVERAGE_DIFFICULTY), math.log1p(c), math.log1p(n - c),
                      (c_all + 5 * prior) / (n_all + 5), math.log1p(n_all), int(s == "reading")]
                     + [int(t == k) for k in QTYPES])
    return np.array(feats, dtype=float)


class SklearnModel:                            # M5 logistic (PFA-like), M6 decision tree, M7 naive Bayes
    def __init__(self, name, estimator):
        self.name, self.est = name, estimator

    def fit(self, train, stats):
        self.b = difficulty_from(stats)
        self.prior = float(train["is_correct"].mean())
        X, y = [], []
        for _, att in train.groupby("attempt_key", sort=False):
            ts, learner = att["submitted_at"].iloc[0], att["learner_key"].iloc[0]
            hist = train[(train["learner_key"] == learner) & (train["submitted_at"] < ts)]
            X.append(features(hist, att, self.b, self.prior))
            y.append(att["is_correct"].to_numpy())
        self.est.fit(np.vstack(X), np.concatenate(y))

    def predict(self, history, rows):
        return self.est.predict_proba(features(history, rows, self.b, self.prior))[:, 1]


def all_models() -> list:
    return [GlobalMean(), ItemDifficulty(), LearnerAccuracy(), EwmaTypeAccuracy(), ProductionElo(),
            SklearnModel("M5 logistic (PFA-like)", LogisticRegression(max_iter=2000, C=1.0)),
            SklearnModel("M6 decision tree", DecisionTreeClassifier(max_depth=3, min_samples_leaf=30, random_state=0)),
            SklearnModel("M7 naive Bayes", GaussianNB())]


def elo_ablations() -> list:
    return [ProductionElo("A-noDiff (b = b0)", use_difficulty=False),
            ProductionElo("A-noSmooth (m = 0)", prior_weight=0),
            ProductionElo("A-fixK 0.4", fixed_k=0.4),
            ProductionElo("A-fixK 0.1", fixed_k=0.1),
            ProductionElo("A-noRecency", recency=False)]
