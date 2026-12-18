"""Hand-calculated check for Tier 3 follow_rate_7d / retention_7d activity timestamp."""
import sys
from pathlib import Path

import pandas as pd
import pytest

EVAL_DIR = Path(__file__).resolve().parent.parent
if str(EVAL_DIR) not in sys.path:
    sys.path.insert(0, str(EVAL_DIR))

from tier3_funnel_metrics import compute_tier3_funnel  # noqa: E402

T0 = pd.Timestamp("2026-12-01T09:00:00Z")


def test_follow_and_retention_count_old_open_attempt_submitted_after_impression():
    """Old unlinked open attempt submitted inside (ts, ts+7d] must count in follow_rate_7d & retention_7d."""
    imp = pd.DataFrame([
        {"id": "i1", "learner_key": "L1", "engine": "next_step", "arm": None, "items": [{"test_id": "t1"}], "created_at": T0},
        {"id": "i2", "learner_key": "L2", "engine": "next_step", "arm": None, "items": [{"test_id": "t2"}], "created_at": T0},
        {"id": "i3", "learner_key": "L3", "engine": "next_step", "arm": None, "items": [{"test_id": "t3"}], "created_at": T0},
    ])
    att = pd.DataFrame([
        # L1: started 2d before T0, submitted 1d after T0 (unlinked) -> follow=1, retention=1
        {"id": "a1", "learner_key": "L1", "test_id": "t1", "skill": "reading", "status": "scored",
         "started_at": T0 - pd.Timedelta(days=2), "rec_attributed_at": pd.NaT,
         "submitted_at": T0 + pd.Timedelta(days=1), "rec_impression_id": None, "rec_rank": None, "is_valid_lr": True},
        # L2: submitted 1d before T0 -> follow=0, retention=0
        {"id": "a2", "learner_key": "L2", "test_id": "t2", "skill": "reading", "status": "scored",
         "started_at": T0 - pd.Timedelta(days=2), "rec_attributed_at": pd.NaT,
         "submitted_at": T0 - pd.Timedelta(days=1), "rec_impression_id": None, "rec_rank": None, "is_valid_lr": True},
        # L3: unsubmitted attempt started at T0+2d -> follow=1, retention=1
        {"id": "a3", "learner_key": "L3", "test_id": "t3", "skill": "reading", "status": "in_progress",
         "started_at": T0 + pd.Timedelta(days=2), "rec_attributed_at": pd.NaT,
         "submitted_at": pd.NaT, "rec_impression_id": None, "rec_rank": None, "is_valid_lr": True},
    ])
    ov = compute_tier3_funnel(imp, att, n_boot=200)["overall"]
    assert ov["follow_rate_7d"]["rate"] == pytest.approx(2.0 / 3.0)
    assert ov["retention_7d"]["rate"] == pytest.approx(2.0 / 3.0)
