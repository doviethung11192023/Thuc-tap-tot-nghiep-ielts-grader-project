"""Verification tests for the 8-slide defense deck, charts, script, and doc 08."""
import copy
import json
import re
import sys
from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE

EVAL_DIR = Path(__file__).resolve().parent.parent
ROOT_DIR = EVAL_DIR.parent
if str(EVAL_DIR) not in sys.path:
    sys.path.insert(0, str(EVAL_DIR))

from build_defense_evaluation_slides import DEFAULT_TIER2, build_defense_slides  # noqa: E402
from defense_chart_builder import fmt_vn  # noqa: E402
from defense_slides_limitations_and_tier34 import DEFAULT_TIER34_CHECK, fmt_pct_vn  # noqa: E402

DOC08_PATH = ROOT_DIR / "research" / "evaluation" / "08_THESIS_DEFENSE_PREPARATION.md"
FORBIDDEN_LITERALS = (
    "đã chứng minh hệ thống giúp", "chứng minh hiệu quả", "đã chứng minh hiệu quả",
    "đã triển khai cho người học", "kết quả thực nghiệm cho thấy", "người học tiến bộ nhờ",
    "ndcg", "3 người chấm", "engine a tốt hơn", "engine b tốt hơn",
    "chấm mù hoàn toàn", "tài khoản kiểm thử của nhóm", "icc = 1,", "độ tin cậy rất tốt",
    "đang thực nghiệm trên người học", "đã có kết quả tầng 3", "người dùng thật đã tham gia",
)


def _pptx_all_text(prs: Presentation) -> str:
    chunks = []
    for slide in prs.slides:
        for shape in slide.shapes:
            if shape.has_text_frame:
                chunks.append(shape.text_frame.text)
            if shape.has_table:
                for row in shape.table.rows:
                    chunks.extend(cell.text for cell in row.cells)
        if slide.has_notes_slide:
            chunks.append(slide.notes_slide.notes_text_frame.text)
    return "\n".join(chunks)


def _slide_text(slide) -> str:
    return "\n".join(sh.text_frame.text for sh in slide.shapes if sh.has_text_frame)


def _assert_no_forbidden(text: str, source: str) -> None:
    low = text.lower()
    for term in FORBIDDEN_LITERALS:
        assert term not in low, f"Forbidden '{term}' found in {source}"
    cleaned = re.sub(r"không\s+phải\s+chuyên\s+gia", "", low)
    assert "chuyên gia" not in cleaned, f"Forbidden 'chuyên gia' found in {source}"


def test_pptx_has_eight_slides_with_titles_and_status_table(tmp_path):
    """Generated deck must contain 8 slides, titles, and deployed/off Tier 3/4 status in Slide 2."""
    out = build_defense_slides(out_dir=tmp_path)
    prs = Presentation(out["pptx"])
    assert len(prs.slides) == 8
    for idx, slide in enumerate(prs.slides, start=1):
        titles = [sh.text_frame.text.strip() for sh in slide.shapes if sh.has_text_frame and sh.text_frame.text.strip()]
        assert titles, f"Slide {idx} missing title"

    tbl = next(sh.table for sh in prs.slides[1].shapes if sh.has_table)
    row_by_tier = {row.cells[0].text.strip(): row.cells[3].text.strip() for row in tbl.rows}
    assert "chấm lại" in row_by_tier["Tầng 2"]
    assert "Đã deploy ghi log" in row_by_tier["Tầng 3"] and "chờ người học thật" in row_by_tier["Tầng 3"]
    assert "đang tắt" in row_by_tier["Tầng 4"] and "chờ người học thật" in row_by_tier["Tầng 4"]


def test_slide7_tier34_numbers_and_missing_check_fallback(tmp_path):
    """Slide 7 must include deployed/tag wording, exact tier34_pipeline_check numbers, and missing fallback."""
    t34 = json.loads(DEFAULT_TIER34_CHECK.read_text(encoding="utf-8"))["checks"]
    out = build_defense_slides(out_dir=tmp_path / "with_t34")
    s7_txt = _slide_text(Presentation(out["pptx"]).slides[6])
    scr_txt = out["script"].read_text(encoding="utf-8")

    for val in (fmt_pct_vn(t34["mrt_type1_error"]["value"]), fmt_pct_vn(t34["rct_type1_error"]["value"]),
                fmt_pct_vn(t34["mrt_ci_coverage_and_bias"]["coverage"]), fmt_pct_vn(t34["rct_power"]["value"])):
        assert val in s7_txt
    assert "evaluated-2026-12-18" in s7_txt and "thực nghiệm chưa bật" in s7_txt
    assert "không phải kết quả hiệu quả" in s7_txt
    assert "Số liệu mô phỏng ở đây chỉ chứng minh code phân tích tính đúng, không phải bằng chứng hệ thống giúp người học tiến bộ." in scr_txt

    out_miss = build_defense_slides(out_dir=tmp_path / "missing_t34", tier34_check_path=tmp_path / "missing.json")
    s7_miss = _slide_text(Presentation(out_miss["pptx"]).slides[6])
    scr_miss = out_miss["script"].read_text(encoding="utf-8")
    assert "[chưa chạy kiểm chứng pipeline]" in s7_miss and "[chưa chạy kiểm chứng pipeline]" in scr_miss


def test_slide8_admin_preview_with_and_without_images(tmp_path):
    """Slide 8 must embed 2 pictures when tab1/tab2 exist and show placeholder when missing."""
    prev_dir = tmp_path / "admin_preview"
    prev_dir.mkdir()
    for name in ("tab1.png", "tab2.png"):
        Image.new("RGB", (800, 450), color=(240, 240, 240)).save(prev_dir / name)

    out_img = build_defense_slides(out_dir=tmp_path / "with_img", admin_preview_dir=prev_dir)
    s8_img = Presentation(out_img["pptx"]).slides[7]
    pics = [sh for sh in s8_img.shapes if sh.shape_type == MSO_SHAPE_TYPE.PICTURE]
    assert len(pics) == 2
    assert "[chưa có ảnh trang Admin]" not in _slide_text(s8_img)

    empty_dir = tmp_path / "empty_preview"
    empty_dir.mkdir()
    out_empty = build_defense_slides(out_dir=tmp_path / "no_img", admin_preview_dir=empty_dir)
    s8_empty = Presentation(out_empty["pptx"]).slides[7]
    assert "[chưa có ảnh trang Admin]" in _slide_text(s8_empty)
    scr = out_empty["script"].read_text(encoding="utf-8")
    assert "Trang này giúp nhóm theo dõi gợi ý được hiển thị, được bấm và được làm, theo thời gian thực." in scr
    assert "Hiện số liệu chỉ đến từ tài khoản của nhóm nên chưa phải kết quả đánh giá với người học." in scr


def test_numbers_match_tier2_json(tmp_path):
    """Composite means (Vietnamese comma format) and 12/20 must match tier2_results.json."""
    tier2 = json.loads(DEFAULT_TIER2.read_text(encoding="utf-8"))
    out = build_defense_slides(out_dir=tmp_path)
    prs = Presentation(out["pptx"])
    slide4_txt = _slide_text(prs.slides[3])
    script_txt = out["script"].read_text(encoding="utf-8")
    for m in ("engine_a", "engine_b", "b1"):
        val = fmt_vn(tier2["descriptive"][m]["composite"]["mean"])
        assert val in slide4_txt or val in script_txt
    bc_b = tier2["best_choice"]["engine_b"]
    best_str = f"{bc_b['count']}/{bc_b['n']}"
    assert best_str in slide4_txt and best_str in script_txt


def test_no_forbidden_phrases(tmp_path):
    """PPTX frames+notes, presenter script, and doc 08 must contain zero forbidden phrases."""
    out = build_defense_slides(out_dir=tmp_path)
    prs = Presentation(out["pptx"])
    _assert_no_forbidden(_pptx_all_text(prs), "evaluation-chapter.pptx")
    _assert_no_forbidden(out["script"].read_text(encoding="utf-8"), "evaluation-chapter-script.md")
    _assert_no_forbidden(DOC08_PATH.read_text(encoding="utf-8"), "08_THESIS_DEFENSE_PREPARATION.md")


def test_stability_placeholder_and_auto_fill(tmp_path):
    """Placeholder shows when stability is None and fills 3-decimal ICC when present."""
    tier2 = json.loads(DEFAULT_TIER2.read_text(encoding="utf-8"))
    no_r2 = {**tier2, "stability": None}
    no_r2_p = tmp_path / "tier2_no_r2.json"
    no_r2_p.write_text(json.dumps(no_r2), encoding="utf-8")

    out1 = build_defense_slides(out_dir=tmp_path / "no_r2", tier2_path=no_r2_p)
    prs1 = Presentation(out1["pptx"])
    assert "[chờ vòng 2 – 23/12]" in _slide_text(prs1.slides[3])
    assert "[chờ vòng 2 – 23/12]" in out1["script"].read_text(encoding="utf-8")
    assert next(sh.table for sh in prs1.slides[1].shapes if sh.has_table).rows[2].cells[3].text.strip() == "Đã chạy – vòng 1"

    fake = {**tier2, "stability": {
        "n_scenarios": 5, "n_composites": 15, "n_items": 90,
        "composite_icc": {"icc": 0.86, "ci_low": 0.71, "ci_high": 0.95, "interpretation": "tốt"},
        "item_icc": {"icc": 0.82, "ci_low": 0.74, "ci_high": 0.89, "interpretation": "tốt"},
        "exact_match_pct": 72.2, "within_1_pct": 95.6, "best_same_count": 4,
    }}
    fake_p = tmp_path / "tier2_with_r2.json"
    fake_p.write_text(json.dumps(fake), encoding="utf-8")

    out2 = build_defense_slides(out_dir=tmp_path / "with_r2", tier2_path=fake_p)
    s4_txt = _slide_text(Presentation(out2["pptx"]).slides[3])
    scr_txt = out2["script"].read_text(encoding="utf-8")
    assert "[chờ vòng 2 – 23/12]" not in s4_txt and "[chờ vòng 2 – 23/12]" not in scr_txt and "dự kiến có vào 23/12" not in scr_txt
    assert "1,00 [" not in s4_txt and "0,860" in s4_txt and "0,860" in scr_txt


def test_real_round2_stability_in_slide4(tmp_path):
    """Real Round 2 JSON must render 0,996 and same-day caveat without stale text."""
    out = build_defense_slides(out_dir=tmp_path)
    s4_txt = _slide_text(Presentation(out["pptx"]).slides[3])
    scr_txt = out["script"].read_text(encoding="utf-8")
    assert "0,996" in s4_txt and "cùng ngày" in s4_txt and "1,00 [" not in s4_txt
    assert "(rất tốt)" not in s4_txt and "(rất tốt)" not in scr_txt and "dự kiến có vào 23/12" not in scr_txt


def test_four_png_charts_exist_and_nonempty(tmp_path):
    """All 4 matplotlib PNG charts must exist and be > 10 KB."""
    out = build_defense_slides(out_dir=tmp_path)
    for k in ("composite", "best_choice", "criteria", "tier1"):
        assert out[k].exists() and out[k].stat().st_size > 10_000


def test_reports_and_data_untouched(tmp_path):
    """Building slides must not create or modify any file in evaluation/reports or evaluation/data."""
    def _snap():
        return [(str(p), p.stat().st_mtime_ns) for sub in ("reports", "data") if (EVAL_DIR / sub).exists()
                for p in sorted((EVAL_DIR / sub).rglob("*")) if p.is_file()]

    before = _snap()
    build_defense_slides(out_dir=tmp_path)
    assert before == _snap()
