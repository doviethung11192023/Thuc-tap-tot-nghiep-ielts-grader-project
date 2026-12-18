"""Verify evaluation snapshot exporter preserves exact numbers, hashes, and honesty labels."""
import hashlib
import json
import sys
from pathlib import Path

EVAL_DIR = Path(__file__).resolve().parent.parent
if str(EVAL_DIR) not in sys.path:
    sys.path.insert(0, str(EVAL_DIR))

from export_evaluation_results_snapshot import DEFAULT_REPORTS_DIR, SOURCE_FILES, export_snapshot  # noqa: E402


def test_export_snapshot_matches_source_numbers_and_labels(tmp_path):
    out = tmp_path / "snapshot.json"
    snap = export_snapshot(DEFAULT_REPORTS_DIR, out)
    assert out.is_file()
    loaded = json.loads(out.read_text(encoding="utf-8"))
    assert loaded == snap

    for name in SOURCE_FILES:
        expected_sha = hashlib.sha256((DEFAULT_REPORTS_DIR / name).read_bytes()).hexdigest()
        assert snap["source_sha256"][name] == expected_sha

    t1 = json.loads((DEFAULT_REPORTS_DIR / "tier1_results.json").read_text(encoding="utf-8"))
    t2 = json.loads((DEFAULT_REPORTS_DIR / "tier2_results.json").read_text(encoding="utf-8"))
    t34 = json.loads((DEFAULT_REPORTS_DIR / "tier34_pipeline_check.json").read_text(encoding="utf-8"))
    sim = json.loads((DEFAULT_REPORTS_DIR / "simulated_verification.json").read_text(encoding="utf-8"))

    assert snap["tier1"]["label"] == "Dữ liệu thật chủ yếu là tài khoản test — minh hoạ quy trình"
    assert snap["tier1"]["dataset"] == t1["dataset"]
    split_key = "main (blank = wrong, as production) | split 0.7"
    assert snap["tier1"]["real_split"]["models"] == t1["runs"][split_key]["models"]
    assert snap["tier1"]["simulated"]["models"] == sim["pipeline_check"]["models"]

    assert snap["tier2"]["limitation"] == "1 người đánh giá IELTS 8.0, 20 hồ sơ giả định"
    assert snap["tier2"]["stability_label"] == "Chấm lại cùng ngày — cận trên"
    assert snap["tier2"]["friedman"] == t2["primary"]["friedman"]
    assert snap["tier2"]["pairwise"] == t2["primary"]["pairwise"]
    assert snap["tier2"]["best_choice"] == t2["best_choice"]
    assert snap["tier2"]["stability"] == t2["stability"]
    for m in ("engine_a", "engine_b", "b1"):
        assert snap["tier2"]["composite"][m]["mean"] == t2["descriptive"][m]["composite"]["mean"]
        assert snap["tier2"]["composite"][m]["sd"] == t2["descriptive"][m]["composite"]["sd"]
        for crit, vals in snap["tier2"]["criteria"].items():
            assert vals[m] == t2["descriptive"][m][crit]["mean"]

    assert snap["tier34_pipeline_check"]["label"] == "DỮ LIỆU MÔ PHỎNG — kiểm chứng kỹ thuật, không phải kết quả hiệu quả"
    assert snap["tier34_pipeline_check"]["checks"] == t34["checks"]
