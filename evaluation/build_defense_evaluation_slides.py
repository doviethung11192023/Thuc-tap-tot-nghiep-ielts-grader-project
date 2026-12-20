"""Build 8-slide evaluation defense PowerPoint deck, charts, and presenter script.

Reads Tier 1, simulated verification, Tier 2, and Tier 3-4 check JSONs (read-only)
and writes artifacts into research/evaluation/defense/ (or --out-dir).
"""
import argparse
import json
import sys
from pathlib import Path
from typing import Any, Optional

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.util import Inches, Pt

EVAL_DIR = Path(__file__).resolve().parent
ROOT_DIR = EVAL_DIR.parent
if str(EVAL_DIR) not in sys.path:
    sys.path.insert(0, str(EVAL_DIR))

from defense_chart_builder import fmt_p, fmt_vn, generate_all_charts  # noqa: E402
from defense_script_writer import pair_lookup, render_defense_script, stability_bullet, write_defense_script  # noqa: E402
from defense_slide_admin_preview import DEFAULT_ADMIN_PREVIEW_DIR, build_slide8_admin_preview  # noqa: E402
from defense_slides_limitations_and_tier34 import DEFAULT_TIER34_CHECK, build_slide6_and_7, load_tier34_check  # noqa: E402

DEFAULT_OUT_DIR = ROOT_DIR / "research" / "evaluation" / "defense"
DEFAULT_TIER1 = EVAL_DIR / "reports" / "tier1_results.json"
DEFAULT_SIM = EVAL_DIR / "reports" / "simulated_verification.json"
DEFAULT_TIER2 = EVAL_DIR / "reports" / "tier2_results.json"
DARK, MUTED, ACCENT = RGBColor(0x11, 0x18, 0x27), RGBColor(0x4B, 0x55, 0x63), RGBColor(0x1D, 0x4E, 0xD8)


def _add_title(slide, title_text: str) -> None:
    box = slide.shapes.add_textbox(Inches(0.55), Inches(0.25), Inches(12.2), Inches(0.72))
    tf = box.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = title_text
    p.font.size, p.font.bold, p.font.color.rgb = Pt(26), True, DARK


def _add_bullets(slide, lines: list[str], left: float, top: float, width: float, height: float,
                 size: int = 18, bold_last: bool = False) -> None:
    box = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = box.text_frame
    tf.word_wrap = True
    for idx, line in enumerate(lines):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.text = line
        p.space_after = Pt(6)
        p.font.size = Pt(size)
        p.font.bold = bold_last and idx == len(lines) - 1
        p.font.color.rgb = ACCENT if (bold_last and idx == len(lines) - 1) else DARK


def _set_notes(slide, text: str) -> None:
    slide.notes_slide.notes_text_frame.text = text


def _build_slide1_and_2(prs: Presentation, tier2: dict[str, Any], notes: list[str]) -> None:
    blank = prs.slide_layouts[6]
    s1 = prs.slides.add_slide(blank)
    _add_title(s1, "Câu hỏi đánh giá hệ gợi ý")
    _add_bullets(s1, [
        'Hội đồng đặt câu hỏi: "Gợi ý có đúng và có giúp người học không?" — Tách thành 4 tầng:',
        "1. Tầng 1 (Đo năng lực): Mô hình đo năng lực có dự đoán đúng không?",
        "2. Tầng 2 (Chấm mù): Gợi ý có hợp lý trong mắt người có chuyên môn không?",
        "3. Tầng 3 (Hành vi): Người học có dùng gợi ý không?",
        "4. Tầng 4 (Hiệu quả học tập): Người học có tiến bộ hơn không?",
    ], left=0.7, top=1.4, width=11.9, height=5.3, size=22)
    _set_notes(s1, notes[0])

    t2_status = "Đã chạy – vòng 1 + chấm lại 5 hồ sơ" if tier2.get("stability") else "Đã chạy – vòng 1"
    s2 = prs.slides.add_slide(blank)
    _add_title(s2, "Khung đánh giá 4 tầng và trạng thái hiện tại")
    rows = [
        ("Tầng", "Câu hỏi chính", "Phương pháp", "Trạng thái"),
        ("Tầng 1", "Dự đoán câu kế tiếp?", "Offline Elo vs 7 baseline + mô phỏng", "Đã chạy – minh hoạ quy trình + kiểm chứng mô phỏng"),
        ("Tầng 2", "Gợi ý có hợp lý?", "Chấm mù 20 hồ sơ giả định (IELTS 8.0)", t2_status),
        ("Tầng 3", "Người học có dùng?", "Log hiển thị → bấm → làm → xong", "Đã deploy ghi log (từ 19/12) – chờ người học thật"),
        ("Tầng 4", "Có tiến bộ hơn?", "Micro-randomized & RCT pilot", "Đã deploy chia nhóm (đang tắt) + pipeline phân tích – chờ người học thật"),
    ]
    tbl = s2.shapes.add_table(5, 4, Inches(0.55), Inches(1.28), Inches(12.2), Inches(5.6)).table
    for ci, w in enumerate((1.25, 2.45, 3.65, 4.85)):
        tbl.columns[ci].width = Inches(w)
    for ri, row in enumerate(rows):
        for ci, val in enumerate(row):
            cell = tbl.cell(ri, ci)
            if ri == 0:
                cell.fill.solid()
                cell.fill.fore_color.rgb = RGBColor(0x1F, 0x29, 0x37)
            p = cell.text_frame.paragraphs[0]
            p.text = val
            p.font.size = Pt(17 if ri == 0 else 16)
            p.font.bold = (ri == 0 or ci == 0)
            p.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF) if ri == 0 else DARK
    _set_notes(s2, notes[1])


def _build_slide3_and_4(prs: Presentation, charts: dict[str, Path], tier1: dict, sim: dict, tier2: dict, notes: list[str]) -> None:
    blank = prs.slide_layouts[6]
    sim_m = sim["pipeline_check"]["models"]
    real_run = tier1["runs"]["main (blank = wrong, as production) | split 0.7"]
    real_m = real_run["models"]
    m5_d = real_m["M5 logistic (PFA-like)"]["delta_auc_vs_elo"]

    s3 = prs.slides.add_slide(blank)
    _add_title(s3, "Tầng 1: Mô phỏng kiểm chứng & dữ liệu thật (minh hoạ)")
    s3.shapes.add_picture(str(charts["tier1"]), Inches(1.25), Inches(1.02), height=Inches(4.05))
    _add_bullets(s3, [
        f"• Mô phỏng (60 learner ảo): pipeline đúng, Elo AUC {fmt_vn(sim_m['M4 Elo (production)']['auc'], 3)} gần Oracle ({fmt_vn(sim_m['ORACLE (true theta, b)']['auc'], 3)}).",
        f"• Dữ liệu thật ({real_run['test_learners']} người học (chủ yếu tài khoản test), {real_run['n_test']} câu): CI rộng, không kết luận Elo hơn/kém.",
        f"• Trên dữ liệu test, logistic nhỉnh hơn Elo (Δ {fmt_vn(m5_d['mean'], 3, True)}, CI [{fmt_vn(m5_d['ci95'][0], 3, True)}; {fmt_vn(m5_d['ci95'][1], 3, True)}]) nhưng trên mô phỏng gần ngang nhau ({fmt_vn(sim_m['M5 logistic (PFA-like)']['auc'], 3)} vs {fmt_vn(sim_m['M4 Elo (production)']['auc'], 3)}) — cần kiểm chứng trên người học thật.",
    ], left=0.65, top=5.12, width=12.0, height=2.25, size=18)
    _set_notes(s3, notes[2])

    fr = tier2["primary"]["friedman"]
    p_bb1, p_ab1, p_ab = pair_lookup(tier2, "engine_b", "b1"), pair_lookup(tier2, "engine_a", "b1"), pair_lookup(tier2, "engine_a", "engine_b")
    bc_b = tier2["best_choice"]["engine_b"]
    s4 = prs.slides.add_slide(blank)
    _add_title(s4, "Tầng 2: Kết quả chấm mù trên 20 hồ sơ giả định")
    s4.shapes.add_picture(str(charts["composite"]), Inches(0.65), Inches(0.98), height=Inches(3.60))
    s4.shapes.add_picture(str(charts["best_choice"]), Inches(7.15), Inches(0.98), height=Inches(3.60))
    _add_bullets(s4, [
        f"• 1 người đánh giá IELTS 8.0, X/Y/Z xáo nhãn, 6 tiêu chí | Friedman χ² = {fmt_vn(fr['chi2'], 1)}, {fmt_p(fr['p'])}, W = {fmt_vn(fr['kendall_w'])}.",
        f"• B−B1: {fmt_vn(p_bb1['mean_diff'], 2, True)} [{fmt_vn(p_bb1['ci_low'], 2, True)}; {fmt_vn(p_bb1['ci_high'], 2, True)}] ({fmt_p(p_bb1['p_holm'])}) | A−B1: {fmt_vn(p_ab1['mean_diff'], 2, True)} ({fmt_p(p_ab1['p_holm'])}) | A−B: {fmt_vn(p_ab['mean_diff'], 2, True)} ({fmt_p(p_ab['p_holm'])}).",
        f"• Theo một người đánh giá có IELTS 8.0 chấm mù trên 20 hồ sơ giả định, cả hai engine cá nhân hoá được chấm hợp lý hơn giáo trình chung; Engine B được chọn tốt nhất ở {bc_b['count']}/{bc_b['n']} hồ sơ.",
        stability_bullet(tier2),
    ], left=0.55, top=4.68, width=12.25, height=2.72, size=18)
    _set_notes(s4, notes[3])


def _build_slide5(prs: Presentation, charts: dict[str, Path], tier2: dict, notes: list[str]) -> None:
    blank = prs.slide_layouts[6]
    d = tier2["descriptive"]
    s5 = prs.slides.add_slide(blank)
    _add_title(s5, "Phát hiện theo tiêu chí & 4 hướng cải tiến ưu tiên")
    s5.shapes.add_picture(str(charts["criteria"]), Inches(0.45), Inches(1.25), width=Inches(6.95))
    _add_bullets(s5, [
        "• A & B cùng kỹ năng ở 20/20 hồ sơ; khác cách đóng gói.",
        f"• A khả thi nhất ({fmt_vn(d['engine_a']['feasibility']['mean'])}) nhưng thiếu thi thử, lặp đề cũ, ngược phần.",
        "• Người học mới: lộ trình chẩn đoán đa kỹ năng được chấm cao hơn.",
        "• 4 cải tiến sau bảo vệ: (1) chẩn đoán đa kỹ năng khi khởi động nguội; (2) ưu tiên đề chưa làm; (3) xếp phần đề tăng dần; (4) thi thử định kỳ.",
    ], left=7.55, top=1.20, width=5.35, height=5.8, size=18)
    _set_notes(s5, notes[4])


def build_defense_slides(
    out_dir: Path = DEFAULT_OUT_DIR,
    tier2_path: Path = DEFAULT_TIER2,
    tier1_path: Path = DEFAULT_TIER1,
    sim_path: Path = DEFAULT_SIM,
    tier34_check_path: Optional[Path] = DEFAULT_TIER34_CHECK,
    admin_preview_dir: Optional[Path] = DEFAULT_ADMIN_PREVIEW_DIR,
) -> dict[str, Path]:
    """Generate 4 charts, 8-slide PPTX, and presenter script Markdown into out_dir."""
    out_dir.mkdir(parents=True, exist_ok=True)
    tier1 = json.loads(tier1_path.read_text(encoding="utf-8"))
    sim = json.loads(sim_path.read_text(encoding="utf-8"))
    tier2 = json.loads(tier2_path.read_text(encoding="utf-8"))
    t34_check = load_tier34_check(tier34_check_path)

    charts = generate_all_charts(tier1, sim, tier2, out_dir)
    script_path = write_defense_script(tier1, sim, tier2, out_dir / "evaluation-chapter-script.md", t34_check)
    script_lines = [ln.strip().lstrip("> ").strip() for ln in render_defense_script(tier1, sim, tier2, t34_check).splitlines() if ln.strip().startswith("> *")]

    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
    _build_slide1_and_2(prs, tier2, script_lines)
    _build_slide3_and_4(prs, charts, tier1, sim, tier2, script_lines)
    _build_slide5(prs, charts, tier2, script_lines)
    build_slide6_and_7(prs, _add_title, _add_bullets, _set_notes, t34_check, script_lines)
    build_slide8_admin_preview(prs, _add_title, _add_bullets, _set_notes, admin_preview_dir, script_lines[7])
    pptx_path = out_dir / "evaluation-chapter.pptx"
    prs.save(pptx_path)
    return {**charts, "pptx": pptx_path, "script": script_path}


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="Build 8-slide defense deck & charts")
    ap.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR)
    ap.add_argument("--tier2-json", type=Path, default=DEFAULT_TIER2)
    args = ap.parse_args()
    out = build_defense_slides(out_dir=args.out_dir, tier2_path=args.tier2_json)
    print(f"Built {len(out)} defense artifacts in {args.out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
