"""Synthetic log generator matching Task 06 schema for Tier 3 & Tier 4 pipeline checks.

Every generated table carries `data_origin = 'simulated'` so real-data readers reject it.
Writes default outputs solely to evaluation/data/simulated_t34/ (git-ignored).
"""
import math
from pathlib import Path
from typing import Any, Optional

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
DEFAULT_SIM_DIR = HERE / "data" / "simulated_t34"
BASE_TS = pd.Timestamp("2026-12-01T09:00:00+07:00")


def _sigmoid(x: np.ndarray) -> np.ndarray:
    return 1.0 / (1.0 + np.exp(-x))


def generate_synthetic_logs(
    true_or_mrt: float = 1.5,
    true_d_rct: float = 0.5,
    n_learners: int = 120,
    decisions_per_learner: int = 8,
    icc_learner: float = 0.1,
    attrition: float = 0.15,
    p_treatment: float = 0.5,
    start_rate: float = 0.45,
    follow_rate: float = 0.55,
    rho_rct: float = 0.7,
    n_rct_per_arm: int = 33,
    include_practice_sessions: bool = True,
    resumed_rate: float = 0.15,
    seed: int = 20261218,
    out_dir: Optional[Path] = None,
) -> dict[str, pd.DataFrame]:
    """Simulate MRT impressions/attempts/answers + RCT assignments/pre/post bands."""
    rng = np.random.default_rng(seed)
    n_imp = max(0, n_learners * decisions_per_learner)
    att_rows, ans_rows = [], []

    if n_imp > 0:
        learner_idx = np.repeat(np.arange(n_learners), decisions_per_learner)
        l_keys = [f"sim_mrt_{i:04d}" for i in range(n_learners)]
        imp_l_keys = [l_keys[i] for i in learner_idx]
        imp_ids = [f"imp-{i:06d}" for i in range(n_imp)]
        arms = np.where(rng.random(n_imp) < p_treatment, "treatment", "control")
        skills = rng.choice(["listening", "reading"], size=n_imp)
        weak_types = rng.choice(["true_false_not_given", "matching", "completion"], size=n_imp)
        base_ns = int(BASE_TS.as_unit("ns").value)
        day_ns = np.tile(np.arange(decisions_per_learner, dtype=np.int64) * 3 * 86_400_000_000_000, n_learners)
        imp_ns = base_ns + day_ns
        target_tids = np.array([f"test-{i % 4}" for i in range(n_imp)], dtype=object)
        other_tids = np.array([f"other-{i % 4}" for i in range(n_imp)], dtype=object)
        imp_df = pd.DataFrame({
            "id": imp_ids, "learner_key": imp_l_keys, "engine": "next_step", "algorithm_version": "sim@1.0",
            "experiment_key": "mrt_sim", "arm": arms, "priority_skill": skills,
            "weak_spot": [{"key": wt} for wt in weak_types],
            "items": [[{"rank": 1, "test_id": tid, "parts": [1], "kind": "part"}] for tid in target_tids],
            "context": [{"days_left": int(d), "n_attempts": int(a)}
                        for d, a in zip(rng.integers(15, 90, size=n_imp), rng.integers(2, 10, size=n_imp))],
            "list_hash": [f"h-{i:06d}" for i in range(n_imp)],
            "created_at": pd.to_datetime(imp_ns, unit="ns", utc=True), "data_origin": "simulated",
        })
        sigma_u = math.sqrt((math.pi ** 2 / 3.0) * icc_learner / max(0.05, 1.0 - icc_learner))
        u_learner = rng.normal(0.0, sigma_u, size=n_learners)
        scale = math.sqrt(1.0 + 0.346 * (sigma_u ** 2))
        b0_cond, b1_cond = math.log(0.60 / 0.40) * scale, math.log(true_or_mrt) * scale
        q_per_att = 6

        did_start = rng.random(n_imp) < start_rate
        p_extra = max(0.0, (follow_rate - start_rate) / max(1e-6, 1.0 - start_rate))
        did_follow = did_start | (rng.random(n_imp) < p_extra)
        chosen_tids = np.where(did_follow, target_tids, other_tids)
        sub_ns = imp_ns + rng.integers(2, 48, size=n_imp, dtype=np.int64) * 3_600_000_000_000
        mrt_att_ids = np.array([f"att-mrt-{i:06d}" for i in range(n_imp)], dtype=object)
        rng_res = np.random.default_rng(seed + 99991)
        is_resumed = did_start & (rng_res.random(n_imp) < resumed_rate)
        started_ns = np.where(is_resumed, imp_ns - 24 * 3_600_000_000_000, imp_ns + 3_600_000_000_000)
        attr_dt = pd.Series(pd.to_datetime(imp_ns + 3_600_000_000_000, unit="ns", utc=True)).where(did_start)
        mrt_att_df = pd.DataFrame({
            "id": mrt_att_ids, "learner_key": imp_l_keys, "test_id": chosen_tids, "skill": skills,
            "mode": "practice", "status": "scored",
            "started_at": pd.to_datetime(started_ns, unit="ns", utc=True),
            "submitted_at": pd.to_datetime(sub_ns, unit="ns", utc=True),
            "band": np.nan, "rec_impression_id": np.where(did_start, imp_ids, None),
            "rec_rank": np.where(did_start, rng.choice([1, 2, 3], size=n_imp), None),
            "rec_attributed_at": attr_dt,
            "non_empty": 10, "is_valid_lr": True, "data_origin": "simulated",
        })
        p_q = _sigmoid(b0_cond + u_learner[learner_idx] + b1_cond * (arms == "treatment").astype(float))
        y_q = rng.binomial(1, np.repeat(p_q, q_per_att)).astype(bool)
        answers_df = pd.DataFrame({
            "learner_key": np.repeat(imp_l_keys, q_per_att), "attempt_id": np.repeat(mrt_att_ids, q_per_att),
            "test_id": np.repeat(chosen_tids, q_per_att), "skill": np.repeat(skills, q_per_att),
            "submitted_at": pd.to_datetime(np.repeat(sub_ns, q_per_att), unit="ns", utc=True),
            "question_id": np.arange(n_imp * q_per_att).astype(str),
            "question_type": np.repeat(weak_types, q_per_att), "is_correct": y_q,
            "is_valid_lr": True, "data_origin": "simulated",
        })
    else:
        imp_df = pd.DataFrame(columns=["id", "learner_key", "engine", "algorithm_version", "experiment_key",
                                       "arm", "priority_skill", "weak_spot", "items", "context", "list_hash", "created_at", "data_origin"])
        mrt_att_df = pd.DataFrame()
        answers_df = pd.DataFrame()

    assign_rows = []
    if n_rct_per_arm > 0:
        n_rct = n_rct_per_arm * 2
        rct_arms = ["treatment"] * n_rct_per_arm + ["control"] * n_rct_per_arm
        rng.shuffle(rct_arms)
        sd_band = 0.8
        pre_bands = rng.normal(6.0, sd_band, size=n_rct)
        eps = rng.normal(0.0, sd_band * math.sqrt(max(0.01, 1.0 - rho_rct ** 2)), size=n_rct)
        for idx in range(n_rct):
            lk = f"sim_rct_{idx:04d}"
            t0 = BASE_TS + pd.Timedelta(days=int(idx % 5))
            arm = rct_arms[idx]
            assign_rows.append({
                "learner_key": lk, "experiment_key": "rct_sim", "arm": arm,
                "consent_at": t0 - pd.Timedelta(minutes=5), "assigned_at": t0, "data_origin": "simulated",
            })
            pre_b = float(np.clip(round(pre_bands[idx] * 2) / 2, 4.0, 9.0))
            att_rows.append({
                "id": f"att-rct-pre-{idx}", "learner_key": lk, "test_id": "mock-pre", "skill": "reading",
                "mode": "placement", "status": "scored", "started_at": t0 - pd.Timedelta(days=2, hours=1),
                "submitted_at": t0 - pd.Timedelta(days=2), "band": pre_b,
                "rec_impression_id": None, "rec_rank": None, "non_empty": 40, "is_valid_lr": True, "data_origin": "simulated",
            })
            if include_practice_sessions:
                for s_day in range(2, 26, 3):
                    att_rows.append({
                        "id": f"att-rct-st-{idx}-{s_day}", "learner_key": lk, "test_id": "prac-1", "skill": "reading",
                        "mode": "practice", "status": "scored", "started_at": t0 + pd.Timedelta(days=s_day),
                        "submitted_at": t0 + pd.Timedelta(days=s_day, hours=1), "band": None,
                        "rec_impression_id": None, "rec_rank": None, "non_empty": 12, "is_valid_lr": True, "data_origin": "simulated",
                    })
            if rng.random() >= attrition:
                raw_post = 6.0 + rho_rct * (pre_bands[idx] - 6.0) + eps[idx] + (true_d_rct * sd_band if arm == "treatment" else 0.0)
                att_rows.append({
                    "id": f"att-rct-post-{idx}", "learner_key": lk, "test_id": "mock-post", "skill": "reading",
                    "mode": "mock", "status": "scored", "started_at": t0 + pd.Timedelta(days=28),
                    "submitted_at": t0 + pd.Timedelta(days=28, hours=1), "band": float(np.clip(raw_post, 4.0, 9.0)),
                    "rec_impression_id": None, "rec_rank": None, "non_empty": 40, "is_valid_lr": True, "data_origin": "simulated",
                })

    rct_att_df = pd.DataFrame(att_rows)
    if not rct_att_df.empty:
        rct_att_df["rec_attributed_at"] = pd.NaT
        for col in ("started_at", "submitted_at", "rec_attributed_at"):
            rct_att_df[col] = pd.to_datetime(rct_att_df[col], utc=True)
    frames = [df for df in (mrt_att_df, rct_att_df) if not df.empty]
    attempts_df = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()
    if not attempts_df.empty:
        attempts_df["rec_attributed_at"] = pd.to_datetime(attempts_df["rec_attributed_at"], utc=True)
    assignments_df = pd.DataFrame(assign_rows)
    if not assignments_df.empty:
        for col in ("consent_at", "assigned_at"):
            assignments_df[col] = pd.to_datetime(assignments_df[col], utc=True)

    out = {"impressions": imp_df, "attempts": attempts_df, "assignments": assignments_df, "answers": answers_df}
    if out_dir is not None:
        out_dir.mkdir(parents=True, exist_ok=True)
        for name, df in out.items():
            df.to_parquet(out_dir / f"{name}.parquet", index=False)
    return out


if __name__ == "__main__":
    generate_synthetic_logs(out_dir=DEFAULT_SIM_DIR)
    print(f"Generated synthetic Tier 3/4 logs in {DEFAULT_SIM_DIR}")
