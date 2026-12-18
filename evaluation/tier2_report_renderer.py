"""Markdown report renderer for Tier 2 blind vignette rating analysis (§5).

Outputs purely descriptive and inferential statistics (p, Holm-adjusted p, effect
sizes, and bootstrap/Wilson CIs) plus verbatim qualitative notes and fixed limitations,
without drawing comparative superiority conclusions.
"""
from typing import Any

METHOD_NAMES = {"engine_a": "Engine A", "engine_b": "Engine B", "b1": "B1 mặc định"}
FIXED_LIMITATIONS = [
    "- Chỉ có 1 người đánh giá (IELTS 8.0, không phải chuyên gia giảng dạy); không đo được độ đồng thuận giữa nhiều người chấm; đã đo độ nhất quán của chính người chấm (intra-rater) nhưng chấm lại trong cùng ngày.",
    "- 20 kịch bản là hồ sơ **giả định** (vignette), không phải người học thật; kết quả đánh giá mức hợp lý của gợi ý, **không** đánh giá hiệu quả học tập.",
    "- Cỡ mẫu 20 không đủ power để khẳng định khác biệt cỡ trung bình (cần khoảng 33 kịch bản cho dz = 0,5); ưu tiên đọc effect size và khoảng tin cậy.",
    "- Định dạng gợi ý (theo phần đề hay cả đề, vị trí bài thi thử, trộn kỹ năng) có thể giúp người chấm đoán được phương pháp; tính mù không tuyệt đối.",
    "- Packet không có thông tin độ khó đề (hệ thống chưa có độ khó hiệu chỉnh), nên không đánh giá tiêu chí độ khó.",
]


def _render_stability(stab: dict[str, Any] | None) -> list[str]:
    if not stab:
        return ["Vòng 2 chưa có."]
    c_icc, i_icc = stab["composite_icc"], stab["item_icc"]
    return [
        f"- **ICC(A,1) trên {stab['n_composites']} composite:** `{c_icc['icc']:.3f}` (95% CI: `[{c_icc['ci_low']:.3f}, {c_icc['ci_high']:.3f}]` — mức **{c_icc['interpretation']}** theo Koo & Li 2016).",
        f"- **ICC(A,1) trên {stab['n_items']} điểm tiêu chí:** `{i_icc['icc']:.3f}` (95% CI: `[{i_icc['ci_low']:.3f}, {i_icc['ci_high']:.3f}]` — mức **{i_icc['interpretation']}** theo Koo & Li 2016).",
        f"- **Trùng khớp tuyệt đối (điểm tiêu chí):** `{stab['exact_match_pct']:.1f}%` | **Lệch ≤ 1 điểm:** `{stab['within_1_pct']:.1f}%`.",
        f"- **Giữ nguyên lựa chọn tốt nhất:** `{stab['best_same_count']}/{stab['n_scenarios']}` kịch bản.",
        "- **Lưu ý:** vòng 2 chấm lại trong cùng ngày với vòng 1 (cách khoảng 8 giờ), nhãn X/Y/Z đã xáo lại; khoảng cách ngắn nên ICC có thể bị thổi phồng do trí nhớ — đọc là cận trên của độ nhất quán intra-rater.",
    ]


def render_tier2_report(res: dict[str, Any]) -> str:
    """Format full 10-section Markdown report from Tier 2 structured results dict."""
    meta = res["meta"]
    lines = [
        "# Báo cáo Phân tích Đánh giá Mù Tầng 2 (Vignette Rater Study)",
        "",
        "## 1. Thông tin chạy",
        f"- **Thời gian chạy:** `{meta['timestamp']}`",
        f"- **Git commit:** `{meta['git_commit']}`",
        f"- **SHA-256 Round 1:** `{meta['round1_sha256']}`",
        f"- **SHA-256 Round 2:** `{meta['round2_sha256'] or 'Vòng 2 chưa có'}`",
        "",
        "## 2. Mô tả",
        "",
        "| Phương pháp | Tiêu chí | Mean | Median | SD | Min | Max |",
        "|---|---|---|---|---|---|---|",
    ]
    for method in ("engine_a", "engine_b", "b1"):
        for crit, st in res["descriptive"][method].items():
            lines.append(
                f"| {METHOD_NAMES[method]} | {crit} | {st['mean']:.2f} | {st['median']:.2f} | {st['sd']:.2f} | {st['min']:.2f} | {st['max']:.2f} |"
            )

    fr = res["primary"]["friedman"]
    lines.extend([
        "",
        "## 3. So sánh chính (trên composite, N = 20 kịch bản chính)",
        f"- **Friedman test:** χ² = `{fr['chi2']:.3f}`, p = `{fr['p']:.4f}`, Kendall's W = `{fr['kendall_w']:.3f}`.",
        "",
        "| Cặp | W stat | p gốc | p (Holm) | rank-biserial r | Hiệu TB | Bootstrap 95% CI |",
        "|---|---|---|---|---|---|---|",
    ])
    for row in res["primary"]["pairwise"]:
        lines.append(
            f"| {row['label']} | {row['stat']:.2f} | {row['p']:.4f} | {row['p_holm']:.4f} | "
            f"{row['r']:+.3f} | {row['mean_diff']:+.3f} | [{row['ci_low']:+.3f}, {row['ci_high']:+.3f}] |"
        )

    lines.extend([
        "",
        "## 4. Phụ (phân tích phụ từng tiêu chí — hiệu chỉnh Holm trên cả 18 kiểm định)",
        "",
        "| Tiêu chí | Cặp | W stat | p gốc | p (Holm-18) | rank-biserial r |",
        "|---|---|---|---|---|---|",
    ])
    for row in res["secondary"]:
        lines.append(f"| {row['criterion']} | {row['label']} | {row['stat']:.2f} | {row['p']:.4f} | {row['p_holm']:.4f} | {row['r']:+.3f} |")

    lines.extend([
        "",
        "## 5. Lựa chọn tốt nhất (kiểm định nhị thức so với p = 1/3)",
        "",
        "| Phương pháp | Số lần chọn | Tỉ lệ | Wilson 95% CI | p (vs 1/3) |",
        "|---|---|---|---|---|",
    ])
    for m in ("engine_a", "engine_b", "b1"):
        bc = res["best_choice"][m]
        lines.append(
            f"| {METHOD_NAMES[m]} | {bc['count']}/{bc['n']} | {bc['rate']*100:.1f}% | "
            f"[{bc['ci_low']*100:.1f}%, {bc['ci_high']*100:.1f}%] | {bc['p']:.4f} |"
        )

    lines.extend([
        "",
        "## 6. Theo nhóm (chỉ mô tả, không kiểm định)",
        "",
        "| Nhóm tình huống | Số kịch bản | Mean Engine A | Mean Engine B | Mean B1 mặc định |",
        "|---|---|---|---|---|",
    ])
    for sg in res["subgroups"]:
        lines.append(
            f"| {sg['name']} | {sg['n']} | {sg['means']['engine_a']:.2f} | {sg['means']['engine_b']:.2f} | {sg['means']['b1']:.2f} |"
        )

    lines.extend([
        "",
        "## 7. Bảng từng kịch bản",
        "",
        "| V-id | Ý đồ | Composite A | Composite B | Composite B1 | Được chọn | Ghi chú người chấm |",
        "|---|---|---|---|---|---|---|",
    ])
    for sc in res["per_scenario"]:
        note_clean = sc["note"].replace("|", "/").replace("\n", " ") or "—"
        lines.append(
            f"| {sc['vignette_id']} | {sc['intent']} | {sc['composites']['engine_a']:.2f} | "
            f"{sc['composites']['engine_b']:.2f} | {sc['composites']['b1']:.2f} | "
            f"{METHOD_NAMES[sc['best_method']]} | {note_clean} |"
        )

    lines.extend(["", "## 8. Độ ổn định (chấm lại vòng 2)", ""])
    lines.extend(_render_stability(res.get("stability")))

    lines.extend(["", "## 9. Định tính (nguyên văn ghi chú theo phương pháp được chọn tốt nhất)", ""])
    for m in ("engine_a", "engine_b", "b1"):
        lines.append(f"### {METHOD_NAMES[m]}")
        notes = res["qualitative"][m]
        if not notes:
            lines.append("- *(Không có ghi chú)*")
        else:
            for item in notes:
                lines.append(f"- **{item['vignette_id']}:** {item['note']}")

    lines.extend(["", "## 10. Giới hạn", ""])
    lines.extend(FIXED_LIMITATIONS)
    return "\n".join(lines) + "\n"
