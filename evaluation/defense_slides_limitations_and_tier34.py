"""Slide 6 (limitations) and Slide 7 (Tier 3-4 readiness) builders for the 7-slide defense deck."""
import json
from pathlib import Path
from typing import Any, Callable, Optional

from defense_chart_builder import fmt_vn
from tier4_power_analysis import ancova_sample_size, mrt_sample_size

EVAL_DIR = Path(__file__).resolve().parent
DEFAULT_TIER34_CHECK = EVAL_DIR / "reports" / "tier34_pipeline_check.json"


def fmt_pct_vn(val: float) -> str:
    """Format a [0, 1] rate as 1-decimal Vietnamese percentage (e.g. '4,5%')."""
    return f"{fmt_vn(val * 100.0, 1)}%"


def load_tier34_check(path: Optional[Path]) -> Optional[dict[str, Any]]:
    """Read tier34_pipeline_check.json if present; return None cleanly otherwise."""
    if path is None or not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def tier34_power_targets() -> dict[str, int]:
    """Compute sample size targets directly from tier4_power_analysis (no hardcoded guesses)."""
    mrt = mrt_sample_size()
    return {
        "mrt_learners": int(round(mrt["learners"], -1)),
        "rct_05": ancova_sample_size(0.5, rho=0.7),
        "rct_03": ancova_sample_size(0.3, rho=0.7),
        "rct_02": ancova_sample_size(0.2, rho=0.7),
    }


def tier34_sim_bullet(check_data: Optional[dict[str, Any]]) -> str:
    """Format Slide 7 simulated verification bullet using live JSON values or placeholder."""
    if check_data is None:
        return "• Kiểm chứng kỹ thuật pipeline phân tích: [chưa chạy kiểm chứng pipeline]."
    c = check_data["checks"]
    pt = tier34_power_targets()
    x = fmt_pct_vn(c["mrt_type1_error"]["value"])
    y = fmt_pct_vn(c["rct_type1_error"]["value"])
    z = fmt_pct_vn(c["mrt_ci_coverage_and_bias"]["coverage"])
    w = fmt_pct_vn(c["rct_power"]["value"])
    return (
        f"• Pipeline phân tích đã kiểm chứng trên dữ liệu mô phỏng: sai số loại I {x} (MRT) / {y} (RCT), "
        f"độ phủ CI {z}, power {w} với {pt['rct_05']} người/nhóm — kiểm chứng kỹ thuật, không phải kết quả hiệu quả."
    )


def build_slide6_and_7(
    prs: Any,
    add_title: Callable,
    add_bullets: Callable,
    set_notes: Callable,
    check_data: Optional[dict[str, Any]],
    notes: list[str],
) -> None:
    """Append Slide 6 (Research Limitations) and Slide 7 (Tier 3-4 Readiness) to prs."""
    blank = prs.slide_layouts[6]
    s6 = prs.slides.add_slide(blank)
    add_title(s6, "Giới hạn nghiên cứu")
    add_bullets(s6, [
        "• Giới hạn: 1 người đánh giá IELTS 8.0 (không phải chuyên gia); 20 hồ sơ giả định; cỡ mẫu nhỏ.",
        "• Chấm lại cùng ngày → độ nhất quán là cận trên, có thể chịu ảnh hưởng trí nhớ.",
        "• Giới hạn mù & dữ liệu: định dạng danh sách dễ lộ phương pháp; kho đề nhỏ; chưa đo độ khó.",
        "• Nhóm không tuyên bố hệ thống đã chứng minh giúp người học tiến bộ; đó là mục tiêu của Tầng 4.",
    ], left=0.7, top=1.45, width=11.9, height=5.4, size=20, bold_last=True)
    set_notes(s6, notes[5])

    pt = tier34_power_targets()
    s7 = prs.slides.add_slide(blank)
    add_title(s7, "Tầng 3–4: đã sẵn sàng, chờ người học thật")
    add_bullets(s7, [
        '• Đã deploy lên production (19/12): ghi log hiển thị → bắt đầu bài; form đồng ý tham gia; chia nhóm A/A, MRT, RCT (đối chứng = giáo trình chung); trang Admin "Đánh giá gợi ý".',
        "• Thuật toán gợi ý giữ nguyên bản đã đánh giá (tag evaluated-2026-12-18). Đang ghi log; thực nghiệm chưa bật — chờ người học thật, phiếu đồng ý và duyệt đạo đức.",
        tier34_sim_bullet(check_data),
        f"• Lộ trình sau bảo vệ: A/A 3 ngày → MRT (≈ {pt['mrt_learners']} người học) hoặc pilot RCT 4 tuần ({pt['rct_05']} người/nhóm cho d = 0,5) — tiền đăng ký trước khi mở dữ liệu.",
    ], left=0.65, top=1.35, width=12.0, height=5.6, size=17)
    set_notes(s7, notes[6])
