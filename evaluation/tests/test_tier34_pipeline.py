"""Unit & verification tests for Tier 3 funnel, Tier 4 MRT/RCT/power/SRM, and pipeline check."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

EVAL_DIR = Path(__file__).resolve().parent.parent
if str(EVAL_DIR) not in sys.path:
    sys.path.insert(0, str(EVAL_DIR))

import run_tier34_analysis as real_cli  # noqa: E402
from run_tier34_pipeline_check import run_pipeline_check  # noqa: E402
from tier34_data_readers import assert_not_simulated  # noqa: E402
from tier3_funnel_metrics import compute_tier3_funnel  # noqa: E402
from tier4_aa_and_srm_checks import srm_check  # noqa: E402
from tier4_mrt_analysis import analyze_mrt  # noqa: E402
from tier4_power_analysis import ancova_sample_size, ttest_sample_size  # noqa: E402
from tier4_rct_analysis import analyze_rct, hedges_g_ancova  # noqa: E402

T0 = pd.Timestamp("2026-12-01T09:00:00Z")


def test_funnel_hand_calculated():
    """Verify 24h start rate, BR-38 valid completion, 7d follow, and 7d retention on 3 learners."""
    imp = pd.DataFrame([
        {"id": "i1", "learner_key": "L1", "engine": "next_step", "arm": "treatment", "items": [{"test_id": "t1"}], "created_at": T0},
        {"id": "i2", "learner_key": "L2", "engine": "next_step", "arm": "control", "items": [{"test_id": "t2"}], "created_at": T0},
        {"id": "i3", "learner_key": "L3", "engine": "roadmap", "arm": "treatment", "items": [{"test_id": "t3"}], "created_at": T0},
    ])
    att = pd.DataFrame([
        # L1: started via link within 2h, scored valid -> start=1, comp=1, follow=1, ret=1
        {"id": "a1", "learner_key": "L1", "test_id": "t1", "skill": "reading", "status": "scored",
         "started_at": T0 + pd.Timedelta(hours=2), "submitted_at": T0 + pd.Timedelta(hours=3),
         "rec_impression_id": "i1", "rec_rank": 1, "is_valid_lr": True},
        # L2: started via link after 30h (>24h), invalid BR-38 -> start=0, comp=0, follow=1, ret=1
        {"id": "a2", "learner_key": "L2", "test_id": "t2", "skill": "reading", "status": "scored",
         "started_at": T0 + pd.Timedelta(hours=30), "submitted_at": T0 + pd.Timedelta(hours=31),
         "rec_impression_id": "i2", "rec_rank": 2, "is_valid_lr": False},
        # L3: started without clicking link (rec_impression_id=None) on t3 within 3 days -> start=0, follow=1, ret=1
        {"id": "a3", "learner_key": "L3", "test_id": "t3", "skill": "reading", "status": "scored",
         "started_at": T0 + pd.Timedelta(days=3), "submitted_at": T0 + pd.Timedelta(days=3, hours=1),
         "rec_impression_id": None, "rec_rank": None, "is_valid_lr": True},
    ])
    ov = compute_tier3_funnel(imp, att, n_boot=200)["overall"]
    assert ov["start_rate_24h"]["rate"] == pytest.approx(1.0 / 3.0)
    assert ov["valid_completion"]["rate"] == pytest.approx(0.5)
    assert ov["follow_rate_7d"]["rate"] == pytest.approx(1.0)
    assert ov["retention_7d"]["rate"] == pytest.approx(1.0)
    assert ov["rank_position"] == {"1": 1, "2": 1, "3": 0, "other": 0}


def test_mrt_selects_next_valid_lr_attempt_within_7d():
    """MRT must skip invalid first attempt, pick 2nd valid attempt inside 7d, ignore >7d attempts."""
    imp = pd.DataFrame([
        {"id": "m1", "learner_key": lk, "experiment_key": "mrt", "arm": ("treatment" if i % 2 == 0 else "control"),
         "priority_skill": "reading", "weak_spot": {"key": "matching"}, "items": [{"test_id": "t1"}],
         "context": {"days_left": 30, "n_attempts": 3}, "created_at": T0}
        for i, lk in enumerate(("L1", "L2", "L3", "L4"))
    ])
    att = pd.DataFrame([
        # L1: invalid first attempt (day 1), valid second attempt (day 2), late attempt (day 10)
        {"id": "bad", "learner_key": "L1", "test_id": "t1", "skill": "reading", "status": "scored",
         "started_at": T0 + pd.Timedelta(days=1), "submitted_at": T0 + pd.Timedelta(days=1, hours=1), "is_valid_lr": False},
        {"id": "good", "learner_key": "L1", "test_id": "t1", "skill": "reading", "status": "scored",
         "started_at": T0 + pd.Timedelta(days=2), "submitted_at": T0 + pd.Timedelta(days=2, hours=1), "is_valid_lr": True},
        {"id": "late", "learner_key": "L1", "test_id": "t1", "skill": "reading", "status": "scored",
         "started_at": T0 + pd.Timedelta(days=10), "submitted_at": T0 + pd.Timedelta(days=10, hours=1), "is_valid_lr": True},
        # L2: valid inside 7d; L3: only >7d (missing!); L4: valid inside 7d
        {"id": "a2", "learner_key": "L2", "test_id": "t1", "skill": "reading", "status": "scored",
         "started_at": T0 + pd.Timedelta(days=1), "submitted_at": T0 + pd.Timedelta(days=1, hours=1), "is_valid_lr": True},
        {"id": "a3_late", "learner_key": "L3", "test_id": "t1", "skill": "reading", "status": "scored",
         "started_at": T0 + pd.Timedelta(days=8), "submitted_at": T0 + pd.Timedelta(days=8, hours=1), "is_valid_lr": True},
        {"id": "a4", "learner_key": "L4", "test_id": "t1", "skill": "reading", "status": "scored",
         "started_at": T0 + pd.Timedelta(days=1), "submitted_at": T0 + pd.Timedelta(days=1, hours=1), "is_valid_lr": True},
    ])
    ans = pd.DataFrame([
        {"attempt_id": "bad", "question_type": "matching", "is_correct": False},
        {"attempt_id": "good", "question_type": "matching", "is_correct": True},
        {"attempt_id": "good", "question_type": "completion", "is_correct": False},
        {"attempt_id": "late", "question_type": "matching", "is_correct": False},
        {"attempt_id": "a2", "question_type": "matching", "is_correct": False},
        {"attempt_id": "a2", "question_type": "matching", "is_correct": True},
        {"attempt_id": "a4", "question_type": "matching", "is_correct": False},
    ])
    res = analyze_mrt(imp, att, ans, experiment_key="mrt")
    assert res["n_missing_attempt"] == 1  # L3 outside 7d
    # L1 ('good' matching=1/1 -> 1.0), L2 (1/2 -> 0.5), L4 (0/1 -> 0.0)
    assert res["sensitivity_impression_gee"]["n"] == 3
    assert res["primary_gee_or"]["n"] == 4


def test_rct_ancova_and_hedges_g_hand_calculated():
    """Verify ITT ANCOVA coefficient (<1e-6 vs statsmodels OLS HC3) and Hedges' g formula."""
    import statsmodels.api as sm

    rows = [
        ("L1", "treatment", 5.0, 6.5), ("L2", "treatment", 6.0, 7.0), ("L3", "treatment", 7.0, 8.0),
        ("L4", "control", 5.0, 5.5), ("L5", "control", 6.0, 6.0), ("L6", "control", 7.0, 7.0),
    ]
    assign = pd.DataFrame([{"learner_key": lk, "experiment_key": "rct", "arm": arm, "assigned_at": T0}
                           for lk, arm, _, _ in rows])
    atts = []
    for lk, _, pre, post in rows:
        atts.append({"id": f"{lk}-pre", "learner_key": lk, "test_id": "m1", "skill": "reading", "mode": "placement",
                     "status": "scored", "started_at": T0 - pd.Timedelta(days=1), "submitted_at": T0 - pd.Timedelta(hours=2),
                     "band": pre, "is_valid_lr": True})
        atts.append({"id": f"{lk}-post", "learner_key": lk, "test_id": "m2", "skill": "reading", "mode": "mock",
                     "status": "scored", "started_at": T0 + pd.Timedelta(days=28), "submitted_at": T0 + pd.Timedelta(days=28, hours=1),
                     "band": post, "is_valid_lr": True})
    res = analyze_rct(assign, pd.DataFrame(atts), experiment_key="rct")
    X = sm.add_constant(pd.DataFrame({"arm": [1, 1, 1, 0, 0, 0], "pre": [5, 6, 7, 5, 6, 7]}, dtype=float))
    expected = sm.OLS([6.5, 7.0, 8.0, 5.5, 6.0, 7.0], X).fit(cov_type="HC3")
    assert res["itt_ancova"]["coef_arm"] == pytest.approx(float(expected.params["arm"]), abs=1e-6)
    g_exp = hedges_g_ancova(float(expected.params["arm"]), np.array([6.5, 7.0, 8.0]), np.array([5.5, 6.0, 7.0]))
    assert res["itt_ancova"]["hedges_g"] == pytest.approx(g_exp["hedges_g"], abs=1e-9)
    assert res["is_pilot"] is True


def test_power_and_srm_rules():
    """Verify sample size tables (doc 05 §5) and SRM threshold detection."""
    assert [ttest_sample_size(d) for d in (0.5, 0.3, 0.2)] == [63, 175, 393]
    assert [ancova_sample_size(d, rho=0.7) for d in (0.5, 0.3, 0.2)] == [33, 89, 201]
    assert srm_check({"treatment": 500, "control": 500})["alert"] is False
    bad = srm_check({"treatment": 600, "control": 400})
    assert bad["alert"] is True and bad["p"] < 0.001


def test_real_reader_rejects_simulated_dataframe():
    """assert_not_simulated must refuse any DataFrame tagged data_origin='simulated'."""
    df = pd.DataFrame([{"id": "1", "data_origin": "simulated"}])
    with pytest.raises(ValueError, match="simulated"):
        assert_not_simulated(df, "impressions")


def test_real_analysis_exits_code_2_when_impressions_empty_or_missing(monkeypatch, tmp_path, capsys):
    """run_real_analysis must exit 2 without creating report files when impressions table is missing or empty."""
    monkeypatch.setattr(real_cli, "load_rec_attempts", lambda _c: pd.DataFrame())
    for ret in (None, pd.DataFrame()):
        monkeypatch.setattr(real_cli, "load_impressions", lambda _c, r=ret: r)
        code, payload = real_cli.run_real_analysis(object(), out_dir=tmp_path)
        out = capsys.readouterr().out
        assert code == 2 and payload is None and "chưa có dữ liệu" in out
        assert not (tmp_path / "tier34_report.md").exists()
        assert not (tmp_path / "tier34_report.json").exists()
        assert not (EVAL_DIR / "reports" / "tier34_report.md").exists()
        assert not (EVAL_DIR / "reports" / "tier34_report.json").exists()


def test_pipeline_check_smoke_in_tmp_path(tmp_path):
    """Smoke-run pipeline check with small replicates solely in tmp_path."""
    payload = run_pipeline_check(n_mrt=15, n_rct=15, out_dir=tmp_path)
    assert payload["data_origin"] == "simulated"
    md = (tmp_path / "tier34_pipeline_check.md").read_text(encoding="utf-8")
    assert md.splitlines()[0].startswith("> ⚠️ DỮ LIỆU MÔ PHỎNG")
    assert (tmp_path / "tier34_pipeline_check.json").exists()


def test_funnel_resumed_attribution_and_lower_bound():
    """Verify rec_attributed_at window, missing-timestamp pre-impression exclusion, and resumed_share."""
    imp = pd.DataFrame([
        {"id": "i1", "learner_key": "L1", "engine": "next_step", "arm": None, "items": [{"test_id": "t1"}], "created_at": T0},
        {"id": "i2", "learner_key": "L2", "engine": "next_step", "arm": None, "items": [{"test_id": "t2"}], "created_at": T0},
        {"id": "i3", "learner_key": "L3", "engine": "next_step", "arm": None, "items": [{"test_id": "t3"}], "created_at": T0},
    ])
    att = pd.DataFrame([
        # (a) Resumed open attempt: started_at 2d before T0, rec_attributed_at T0+1h -> counts in 24h & resumed_share
        {"id": "a1", "learner_key": "L1", "test_id": "t1", "skill": "reading", "status": "scored",
         "started_at": T0 - pd.Timedelta(days=2), "rec_attributed_at": T0 + pd.Timedelta(hours=1),
         "submitted_at": T0 + pd.Timedelta(hours=2), "rec_impression_id": "i1", "rec_rank": 1, "is_valid_lr": True},
        # (b) Pre-impression attempt with rec_attributed_at=NaT -> excluded by lower bound (ts <= attributed_ts)
        {"id": "a2", "learner_key": "L2", "test_id": "t2", "skill": "reading", "status": "scored",
         "started_at": T0 - pd.Timedelta(days=2), "rec_attributed_at": pd.NaT,
         "submitted_at": T0 + pd.Timedelta(hours=2), "rec_impression_id": "i2", "rec_rank": 1, "is_valid_lr": True},
        # (c) Fresh attempt after T0 without rec_attributed_at -> falls back to started_at=T0+2h -> counts in 24h, not resumed
        {"id": "a3", "learner_key": "L3", "test_id": "t3", "skill": "reading", "status": "scored",
         "started_at": T0 + pd.Timedelta(hours=2), "rec_attributed_at": pd.NaT,
         "submitted_at": T0 + pd.Timedelta(hours=3), "rec_impression_id": "i3", "rec_rank": 2, "is_valid_lr": True},
    ])
    ov = compute_tier3_funnel(imp, att, n_boot=200)["overall"]
    assert ov["start_and_keep_rate_24h"]["rate"] == pytest.approx(2.0 / 3.0)
    assert ov["start_rate_24h"]["rate"] == pytest.approx(2.0 / 3.0)
    assert ov["resumed_share"] == {"rate": pytest.approx(2.0 / 3.0), "n_resumed": 2, "n_attributed": 3}
