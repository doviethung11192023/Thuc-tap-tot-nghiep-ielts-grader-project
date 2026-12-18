"""Tests for Tier 2 blind rating loader, statistics, and report pipeline (Task 02).

All synthetic scoresheets, keys, and output artifacts are written solely under
pytest tmp_path; evaluation/data/expert/ and evaluation/reports/tier2_* stay clean.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest
from openpyxl import Workbook

EVAL_DIR = Path(__file__).resolve().parent.parent
if str(EVAL_DIR) not in sys.path:
    sys.path.insert(0, str(EVAL_DIR))

import run_tier2_vignette_analysis as r2  # noqa: E402
from run_tier2_vignette_analysis import analyze_tier2  # noqa: E402
from tier2_rating_loader import CRITERIA, REQUIRED_COLS, load_and_validate_round  # noqa: E402
from tier2_statistics import holm_adjust, icc_a1, rank_biserial_matched, wilcoxon_pair  # noqa: E402


def _make_key(path: Path, n_main: int = 20, include_practice: bool = True) -> list[dict]:
    perms = [("engine_a", "engine_b", "b1"), ("engine_b", "b1", "engine_a"), ("b1", "engine_a", "engine_b")]
    entries = []
    sno = 1
    if include_practice:
        for i in range(1, 6):
            entries.append({"scenario_no": sno, "vignette_id": f"P{i:02d}", "is_practice": True,
                            "mapping": dict(zip(("X", "Y", "Z"), perms[i % 3]))})
            sno += 1
    for i in range(1, n_main + 1):
        entries.append({"scenario_no": sno, "vignette_id": f"V{i:02d}", "is_practice": False,
                        "mapping": dict(zip(("X", "Y", "Z"), perms[i % 3]))})
        sno += 1
    path.write_text(json.dumps(entries), encoding="utf-8")
    return entries


def _write_xlsx(path: Path, entries: list[dict], score_fn, note_fn=None) -> None:
    wb = Workbook()
    ws = wb.active
    ws.append(list(REQUIRED_COLS))
    for k in entries:
        inv = {m: lbl for lbl, m in k["mapping"].items()}
        best_lbl = inv["engine_a"]
        for lbl in ("X", "Y", "Z"):
            m = k["mapping"][lbl]
            scores = score_fn(k, m)
            best_cell = best_lbl if lbl == "X" else None
            note_cell = note_fn(k, m) if (note_fn and lbl == "X") else ""
            ws.append([k["scenario_no"], lbl, *[scores[c] for c in CRITERIA], best_cell, note_cell])
    wb.save(path)


def test_missing_round1_exits_code_2_without_output(tmp_path, monkeypatch, capsys):
    """Running main() without round1_filled.xlsx must exit 2 and create no report."""
    missing = tmp_path / "round1_filled.xlsx"
    out_md, out_js = tmp_path / "tier2_report.md", tmp_path / "tier2_results.json"
    monkeypatch.setattr(r2, "DEFAULT_R1_XLSX", missing)
    monkeypatch.setattr(r2, "DEFAULT_OUT_MD", out_md)
    monkeypatch.setattr(r2, "DEFAULT_OUT_JSON", out_js)
    assert r2.main() == 2
    assert "Chưa có file chấm thật: evaluation/data/expert/round1_filled.xlsx. Không sinh report." in capsys.readouterr().out
    assert not out_md.exists() and not out_js.exists()


def test_validation_rejects_missing_and_out_of_range_scores(tmp_path):
    """Loader must fail with scenario and column details on missing score or score=6."""
    key_p = tmp_path / "key.json"
    entries = _make_key(key_p, n_main=2, include_practice=False)
    xlsx_p = tmp_path / "bad.xlsx"
    _write_xlsx(xlsx_p, entries, lambda k, m: {c: 4 for c in CRITERIA})
    from openpyxl import load_workbook
    wb = load_workbook(xlsx_p)
    ws = wb.active
    ws["C2"] = None  # scenario 1, label X, relevance
    ws["E5"] = 6     # scenario 2, label X, progression
    wb.save(xlsx_p)

    with pytest.raises(ValueError) as exc:
        load_and_validate_round(xlsx_p, key_p, filter_practice=False)
    msg = str(exc.value)
    assert "Kịch bản 1" in msg and "relevance" in msg
    assert "Kịch bản 2" in msg and "progression" in msg


def test_directional_synthetic_analysis(tmp_path):
    """Synthetic A=5, B=3, B1=1 must give Friedman p<0.05, r=+1, diff=+4, and A=20/20."""
    key1 = tmp_path / "k1.json"
    entries = _make_key(key1, n_main=20, include_practice=True)
    r1_xlsx = tmp_path / "r1.xlsx"
    val_map = {"engine_a": 5, "engine_b": 3, "b1": 1}
    _write_xlsx(r1_xlsx, entries, lambda k, m: {c: val_map[m] for c in CRITERIA}, lambda k, m: f"Ghi chú {k['vignette_id']}")
    res = analyze_tier2(r1_xlsx=r1_xlsx, r2_xlsx=tmp_path / "missing_r2.xlsx", key1_path=key1,
                        key2_path=key1, full_path=None, out_json=tmp_path / "out.json", out_md=tmp_path / "out.md")

    assert res["primary"]["friedman"]["p"] < 0.05
    p_ab1 = next(r for r in res["primary"]["pairwise"] if r["m1"] == "engine_a" and r["m2"] == "b1")
    assert p_ab1["r"] == pytest.approx(1.0)
    assert p_ab1["mean_diff"] == pytest.approx(4.0)
    assert res["best_choice"]["engine_a"]["count"] == 20
    assert "Vòng 2 chưa có." in (tmp_path / "out.md").read_text(encoding="utf-8")

    r2_key_p, r2_xlsx = tmp_path / "k2.json", tmp_path / "r2.xlsx"
    r2_entries = _make_key(r2_key_p, n_main=5, include_practice=False)
    _write_xlsx(r2_xlsx, r2_entries, lambda k, m: {c: val_map[m] for c in CRITERIA})
    res2 = analyze_tier2(r1_xlsx=r1_xlsx, r2_xlsx=r2_xlsx, key1_path=key1, key2_path=r2_key_p,
                         full_path=None, out_json=tmp_path / "o2.json", out_md=tmp_path / "o2.md")
    assert res2["stability"]["best_same_count"] == 5 and res2["stability"]["composite_icc"]["icc"] == pytest.approx(1.0)


def test_tied_zero_diff_wilcoxon_no_error():
    """All-equal pairs must yield p=1.0 and r=0.0 without throwing."""
    arr = np.full(20, 4.0)
    res = wilcoxon_pair(arr, arr)
    assert res["p"] == 1.0 and res["r"] == 0.0


def test_icc_identical_and_hand_calculated():
    """ICC(A,1) must equal 1.0 on identical retest and match n=5,k=2 hand calculation (15/17)."""
    x = np.array([1.0, 2.0, 3.0, 4.0, 5.0])
    assert icc_a1(x, x) == pytest.approx(1.0)
    # Hand calculation for x=[1,2,3,4,5], y=[2,2,4,5,5] (n=5, k=2):
    # row means=[1.5,2.0,3.5,4.5,5.0], grand=3.3 -> SSR=2*(3.24+1.69+0.04+1.44+2.89)=18.6 -> MSR=4.65
    # col means=[3.0,3.6] -> SSC=5*(0.09+0.09)=0.90 -> MSC=0.90
    # SST=20.10 -> SSE=20.10-18.60-0.90=0.60 -> MSE=0.60/4=0.15
    # ICC(A,1)=(4.65-0.15)/(4.65+0.15+2*(0.90-0.15)/5)=4.50/5.10=15/17
    y = np.array([2.0, 2.0, 4.0, 5.0, 5.0])
    assert icc_a1(x, y) == pytest.approx(15.0 / 17.0, abs=1e-9)


def test_holm_hand_example():
    """Holm adjustment on [0.01, 0.04, 0.03] must match [0.03, 0.06, 0.06]."""
    assert holm_adjust([0.01, 0.04, 0.03]) == pytest.approx([0.03, 0.06, 0.06])


def test_rank_biserial_hand_example():
    """Rank-biserial for d=[+2, -1, +2, +4, 0]: |nz|=[2,1,2,4] -> ranks=[2.5,1,2.5,4] -> (9-1)/10=0.8."""
    x = np.array([5.0, 2.0, 4.0, 5.0, 3.0])
    y = np.array([3.0, 3.0, 2.0, 1.0, 3.0])
    assert rank_biserial_matched(x, y) == pytest.approx(0.8)


def test_label_decoding_with_fake_key(tmp_path):
    """(scenario_no, label) must decode accurately to method and best_method via custom key."""
    key_p = tmp_path / "mini_key.json"
    entries = [{"scenario_no": 1, "vignette_id": "V07", "is_practice": False,
                "mapping": {"X": "b1", "Y": "engine_b", "Z": "engine_a"}}]
    key_p.write_text(json.dumps(entries), encoding="utf-8")
    xlsx_p = tmp_path / "mini.xlsx"
    wb = Workbook()
    ws = wb.active
    ws.append(list(REQUIRED_COLS))
    ws.append([1, "X", 1, 1, 1, 1, 1, 1, "Z", "note X"])
    ws.append([1, "Y", 3, 3, 3, 3, 3, 3, None, ""])
    ws.append([1, "Z", 5, 5, 5, 5, 5, 5, None, ""])
    wb.save(xlsx_p)
    decoded = load_and_validate_round(xlsx_p, key_p, filter_practice=False)
    by_m = decoded["scenarios"][0]["by_method"]
    assert by_m["b1"]["composite"] == 1.0 and by_m["engine_b"]["composite"] == 3.0 and by_m["engine_a"]["composite"] == 5.0
    assert decoded["scenarios"][0]["best_method"] == "engine_a"


def test_no_fake_expert_or_tier2_report_files_left_behind(tmp_path):
    """Running analyze_tier2 into tmp_path must not modify evaluation/data/expert or reports/."""
    def _snap():
        out = []
        for sub in (EVAL_DIR / "data" / "expert", EVAL_DIR / "reports"):
            if sub.exists():
                out.extend((str(p), p.stat().st_mtime_ns) for p in sorted(sub.rglob("*")) if p.is_file())
        return out

    before = _snap()
    key1 = _make_key(tmp_path / "k1.json", n_main=20, include_practice=True)
    # Build tiny synthetic workbook in tmp_path only
    wb = Workbook()
    ws = wb.active
    ws.append(list(REQUIRED_COLS))
    for k in key1:
        inv = {m: lbl for lbl, m in k["mapping"].items()}
        for lbl in ("X", "Y", "Z"):
            ws.append([k["scenario_no"], lbl, 3, 3, 3, 3, 3, 3, inv["engine_a"] if lbl == "X" else None, ""])
    xlsx_p = tmp_path / "r1.xlsx"
    wb.save(xlsx_p)
    analyze_tier2(r1_xlsx=xlsx_p, r2_xlsx=None, key1_path=tmp_path / "k1.json", full_path=None,
                  out_json=tmp_path / "res.json", out_md=tmp_path / "rep.md")
    assert _snap() == before
