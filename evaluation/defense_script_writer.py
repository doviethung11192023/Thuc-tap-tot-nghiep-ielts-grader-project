"""Generate spoken Vietnamese presenter script for the 8-slide evaluation chapter.

Produces a concise 30-45 second script per slide in the same respectful defense
voice ("em" / "quý thầy cô") using live numbers parsed from Tier 1/2/3-4 JSON files.
"""
from pathlib import Path
from typing import Any, Optional

from defense_chart_builder import fmt_p, fmt_vn
from defense_slides_limitations_and_tier34 import fmt_pct_vn, tier34_power_targets

# Nguồn: thời điểm lưu 2 file chấm (Round 1: 18/12 13:44, Round 2: 18/12 21:57, +07)
RETEST_INTERVAL_NOTE = "chấm lại 5 hồ sơ trong cùng ngày, cách vòng 1 khoảng 8 giờ"


def stability_summary(tier2: dict[str, Any]) -> str:
    """Return Round 2 stability string (3-decimal ICC, no rating label) or waiting placeholder."""
    stab = tier2.get("stability")
    if not stab:
        return "[chờ vòng 2 – 23/12]"
    c = stab["composite_icc"]
    return (
        f"ICC(A,1) composite = {fmt_vn(c['icc'], 3)} "
        f"[{fmt_vn(c['ci_low'], 3)}; {fmt_vn(c['ci_high'], 3)}], "
        f"trùng khớp tiêu chí {fmt_vn(stab['exact_match_pct'], 1)}%, "
        f"giữ lựa chọn tốt nhất {stab['best_same_count']}/{stab['n_scenarios']} "
        f"({RETEST_INTERVAL_NOTE}; khoảng cách ngắn nên có thể chịu ảnh hưởng trí nhớ, đọc là cận trên)"
    )


def stability_bullet(tier2: dict[str, Any]) -> str:
    """Return compact Slide 4 bullet summarizing Round 2 stability from JSON."""
    stab = tier2.get("stability")
    if not stab:
        return "• Độ ổn định chấm lại: [chờ vòng 2 – 23/12]."
    c = stab["composite_icc"]
    return (
        f"• Chấm lại {stab['n_scenarios']} hồ sơ (cùng ngày, nhãn xáo lại): "
        f"ICC(A,1) = {fmt_vn(c['icc'], 3)} [{fmt_vn(c['ci_low'], 3)}; {fmt_vn(c['ci_high'], 3)}], "
        f"trùng {fmt_vn(stab['exact_match_pct'], 1)}%, giữ lựa chọn {stab['best_same_count']}/{stab['n_scenarios']} "
        "— cận trên, có thể ảnh hưởng trí nhớ."
    )


def pair_lookup(tier2: dict[str, Any], m1: str, m2: str) -> dict[str, Any]:
    """Find pairwise comparison record between m1 and m2 in Tier 2 results."""
    return next(r for r in tier2["primary"]["pairwise"] if r["m1"] == m1 and r["m2"] == m2)


def render_defense_script(
    tier1: dict[str, Any],
    sim: dict[str, Any],
    tier2: dict[str, Any],
    tier34_check: Optional[dict[str, Any]] = None,
) -> str:
    """Render evaluation-chapter-script.md with exact JSON numbers and required wording."""
    sim_m = sim["pipeline_check"]["models"]
    real_run = tier1["runs"]["main (blank = wrong, as production) | split 0.7"]
    real_m = real_run["models"]
    m5_d = real_m["M5 logistic (PFA-like)"]["delta_auc_vs_elo"]

    desc = tier2["descriptive"]
    comp_a = fmt_vn(desc["engine_a"]["composite"]["mean"])
    comp_b = fmt_vn(desc["engine_b"]["composite"]["mean"])
    comp_b1 = fmt_vn(desc["b1"]["composite"]["mean"])
    fr = tier2["primary"]["friedman"]
    p_ab1 = pair_lookup(tier2, "engine_a", "b1")
    p_bb1 = pair_lookup(tier2, "engine_b", "b1")
    p_ab = pair_lookup(tier2, "engine_a", "engine_b")
    bc_b, bc_a, bc_b1 = tier2["best_choice"]["engine_b"], tier2["best_choice"]["engine_a"], tier2["best_choice"]["b1"]

    has_stab = bool(tier2.get("stability"))
    stab_txt = stability_summary(tier2)
    s2_r2 = (
        "trên 20 hồ sơ giả định, và đã chấm lại 5 hồ sơ để kiểm tra độ nhất quán của chính người chấm."
        if has_stab
        else "trên 20 hồ sơ giả định; vòng 2 kiểm tra độ ổn định dự kiến có vào 23/12."
    )
    s4_r2 = (
        f"Khi chấm lại 5 hồ sơ với nhãn đã xáo lại, điểm gần như trùng khớp: {stab_txt}. "
        "Tuy nhiên đây chỉ là độ nhất quán của một người chấm trong thời gian ngắn, chưa phải đồng thuận giữa nhiều người chấm."
        if has_stab
        else f"Độ ổn định chấm lại: {stab_txt}."
    )
    pt = tier34_power_targets()
    if tier34_check is None:
        s7_sim = "[chưa chạy kiểm chứng pipeline]"
    else:
        c = tier34_check["checks"]
        s7_sim = (
            f"sai số loại I {fmt_pct_vn(c['mrt_type1_error']['value'])} với MRT và {fmt_pct_vn(c['rct_type1_error']['value'])} với RCT, "
            f"độ phủ CI MRT {fmt_pct_vn(c['mrt_ci_coverage_and_bias']['coverage'])}, và power {fmt_pct_vn(c['rct_power']['value'])} ở cỡ mẫu {pt['rct_05']} người mỗi nhóm"
        )

    lines = [
        "# Kịch bản thuyết trình 8 slide — Chương Đánh giá Hệ gợi ý (Bảo vệ 26/12/2026)",
        "",
        "> Tổng thời lượng dự kiến ~5 phút (~30–45 giây/slide). Mọi số liệu được sinh trực tiếp từ JSON kết quả.",
        "",
        "## Slide 1: Câu hỏi đánh giá hệ gợi ý (~35 giây)",
        "- **Lời nói nguyên văn:**",
        '  > *"Kính thưa quý thầy cô trong Hội đồng, ở phiên phản biện trước, Hội đồng nhận xét hệ thống mới giải thích được cách đề xuất chứ chưa có đánh giá chất lượng gợi ý. Để trả lời trọn vẹn câu hỏi gợi ý có đúng và có giúp người học hay không, tụi em tách thành 4 câu hỏi tương ứng 4 tầng đo lường: (1) Mô hình năng lực có dự đoán đúng câu kế tiếp không? (2) Gợi ý có hợp lý trong mắt người đánh giá không? (3) Người học có thật sự bấm và làm theo gợi ý không? Và (4) Người học có tiến bộ hơn không?"*',
        "",
        "## Slide 2: Khung đánh giá 4 tầng và trạng thái hiện tại (~35 giây)",
        "- **Lời nói nguyên văn:**",
        f'  > *"Thưa quý thầy cô, đây là bức tranh trung thực về trạng thái hiện tại của cả 4 tầng. Tầng 1 đánh giá offline đã chạy xong để kiểm chứng pipeline trên dữ liệu mô phỏng và minh hoạ quy trình trên dữ liệu thật hiện có. Tầng 2 đã hoàn thành vòng 1 chấm mù bởi người đánh giá có IELTS 8.0 {s2_r2} Còn Tầng 3 và Tầng 4 tụi em đã deploy hạ tầng đo lên hệ thống thật từ ngày 19/12 và đang bật ghi log hiển thị gợi ý; thực nghiệm chia nhóm đang tắt, thuật toán gợi ý giữ nguyên bản đã đánh giá để chờ người học thật sau bảo vệ."*',
        "",
        "## Slide 3: Kết quả Tầng 1 — Mô hình năng lực người học (~40 giây)",
        "- **Lời nói nguyên văn:**",
        f'  > *"Ở Tầng 1, trước hết tụi em kiểm chứng pipeline bằng 60 learner mô phỏng theo mô hình Rasch: kết quả đúng lý thuyết khi Elo đạt AUC {fmt_vn(sim_m["M4 Elo (production)"]["auc"], 3)}, tiệm cận mức Oracle lý tưởng {fmt_vn(sim_m["ORACLE (true theta, b)"]["auc"], 3)} và vượt hẳn M0 {fmt_vn(sim_m["M0 global mean"]["auc"], 3)}. Trên dữ liệu thật của hệ thống (tại mốc chia 0,7 chỉ có {real_run["test_learners"]} người học, chủ yếu là tài khoản test của nhóm, {real_run["n_test"]} câu), khoảng tin cậy rất rộng nên em không kết luận Elo hơn hay kém baseline. Trên dữ liệu test, logistic nhỉnh hơn Elo (Δ {fmt_vn(m5_d["mean"], 3, signed=True)}, CI [{fmt_vn(m5_d["ci95"][0], 3, signed=True)}; {fmt_vn(m5_d["ci95"][1], 3, signed=True)}]) nhưng trên mô phỏng hai mô hình gần như ngang nhau ({fmt_vn(sim_m["M5 logistic (PFA-like)"]["auc"], 3)} so với {fmt_vn(sim_m["M4 Elo (production)"]["auc"], 3)}). Đây là giả thuyết cần kiểm tra lại trên người học thật."*',
        "",
        "## Slide 4: Kết quả Tầng 2 — Chấm mù trên 20 hồ sơ giả định (~45 giây)",
        "- **Lời nói nguyên văn:**",
        f'  > *"Sang Tầng 2, một người đánh giá có IELTS 8.0 đã chấm mù 20 hồ sơ chính (kèm 5 hồ sơ luyện tập đầu) trên 3 danh sách gắn nhãn ẩn X, Y, Z xáo ngẫu nhiên, theo 6 tiêu chí từ 1 đến 5. Kết quả kiểm định Friedman cho χ² = {fmt_vn(fr["chi2"], 1)}, {fmt_p(fr["p"])}, Kendall’s W = {fmt_vn(fr["kendall_w"])}. Điểm trung bình tổng hợp đạt {comp_b} cho Engine B – Lộ trình cá nhân, {comp_a} cho Engine A – Bước tiếp theo và {comp_b1} cho B1 – Giáo trình chung. Qua hiệu chỉnh Holm, B vượt B1 {fmt_vn(p_bb1["mean_diff"], 2, signed=True)} ({fmt_p(p_bb1["p_holm"])}), A vượt B1 {fmt_vn(p_ab1["mean_diff"], 2, signed=True)} ({fmt_p(p_ab1["p_holm"])}), và B cao hơn A {fmt_vn(-p_ab["mean_diff"], 2, signed=True)} ({fmt_p(p_ab["p_holm"])}). Theo một người đánh giá có IELTS 8.0 chấm mù trên 20 hồ sơ giả định, cả hai engine cá nhân hoá được chấm hợp lý hơn giáo trình chung; Engine B được chọn tốt nhất ở {bc_b["count"]}/{bc_b["n"]} hồ sơ (so với {bc_a["count"]}/{bc_a["n"]} của A và {bc_b1["count"]}/{bc_b1["n"]} của B1). {s4_r2}"*',
        "",
        "## Slide 5: Phát hiện chi tiết và 4 hướng cải tiến ưu tiên (~40 giây)",
        "- **Lời nói nguyên văn:**",
        f'  > *"Nhìn vào biểu đồ 6 tiêu chí, A và B chọn cùng kỹ năng ưu tiên ở 20/20 hồ sơ, nên sự chênh lệch nằm ở cách đóng gói danh sách. Engine A đạt Khả thi rất cao ({fmt_vn(desc["engine_a"]["feasibility"]["mean"])}) nhờ chia nhỏ từng phần đề, nhưng bị trừ ở Đầy đủ ({fmt_vn(desc["engine_a"]["completeness"]["mean"])}) và Trình tự ({fmt_vn(desc["engine_a"]["progression"]["mean"])}) vì thiếu thi thử định kỳ, lặp đề đã làm và ngược thứ tự phần. Ngoài ra, với người học mới chưa có dữ liệu hoặc lệch đều 4 kỹ năng, người chấm đánh giá cao lộ trình chẩn đoán trải đều nhiều kỹ năng hơn. Từ đó tụi em rút ra 4 cải tiến ưu tiên sau bảo vệ: lộ trình chẩn đoán đa kỹ năng cho khởi động nguội, ưu tiên đề chưa từng làm trước khi lặp đề cũ, sắp thứ tự phần đề tăng dần, và nhắc thi thử theo chu kỳ không chỉ khi còn ≤ 14 ngày."*',
        "",
        "## Slide 6: Giới hạn nghiên cứu (~35 giây)",
        "- **Lời nói nguyên văn:**",
        '  > *"Thưa Hội đồng, tụi em xin nêu thẳng các giới hạn của đợt đánh giá hiện tại: mới có 1 người chấm có IELTS 8.0 (không phải chuyên gia giảng dạy); 20 hồ sơ là giả định; cỡ mẫu nhỏ; chấm lại cùng ngày nên độ nhất quán chỉ là cận trên vì có thể chịu ảnh hưởng trí nhớ; định dạng danh sách có thể giúp đoán phương pháp nên tính mù không tuyệt đối; kho đề nhỏ và chưa đo được tiêu chí độ khó. Nhóm không tuyên bố hệ thống đã chứng minh giúp người học tiến bộ; đó là mục tiêu của Tầng 4."*',
        "",
        "## Slide 7: Tầng 3–4 — đã sẵn sàng, chờ người học thật (~40 giây)",
        "- **Lời nói nguyên văn:**",
        f'  > *"Để chuẩn bị cho đánh giá Tầng 3 và 4 sau bảo vệ, tụi em đã hoàn thiện và deploy hạ tầng đo lên hệ thống thật từ ngày 19/12, giữ nguyên hoàn toàn thuật toán Engine A và B ở bản đã đánh giá tag evaluated-2026-12-18. Hệ thống đã có ghi log hiển thị và lượt bắt đầu bài (kể cả bài làm tiếp), form đồng ý tham gia tự nguyện và cơ chế chia nhóm A/A, MRT, RCT với đối chứng giáo trình chung B1. Hiện tụi em chỉ bật ghi log để kiểm tra luồng dữ liệu với tài khoản nội bộ; phần thực nghiệm chia nhóm vẫn đang tắt để chờ người học thật, phiếu đồng ý và xét duyệt đạo đức. Về phía phân tích, pipeline Tầng 3–4 kiểm chứng trên dữ liệu mô phỏng cho {s7_sim}. Số liệu mô phỏng ở đây chỉ chứng minh code phân tích tính đúng, không phải bằng chứng hệ thống giúp người học tiến bộ. Sau 26/12, tụi em sẽ chạy A/A 3 ngày rồi mới mở MRT khoảng {pt["mrt_learners"]} người học hoặc pilot RCT 4 tuần với {pt["rct_05"]} người mỗi nhóm theo đúng tài liệu tiền đăng ký."*',
        "",
        '## Slide 8: Trang Admin "Đánh giá gợi ý" (~30 giây)',
        "- **Lời nói nguyên văn:**",
        '  > *"Cuối cùng, tụi em đã tích hợp trực tiếp bảng điều khiển Đánh giá gợi ý 4 tầng ngay trong cổng quản trị để minh bạch quy trình đánh giá. Trang này giúp nhóm theo dõi gợi ý được hiển thị, được bấm và được làm, theo thời gian thực. Phần tổng quan đọc tự động các kết quả Tầng 1, Tầng 2 và kiểm chứng pipeline từ snapshot tĩnh; các tab Hành vi, Thực nghiệm và Cá nhân hoá đọc trực tiếp từ cơ sở dữ liệu thật kèm cảnh báo và kiểm tra lệch nhánh SRM. Hiện số liệu chỉ đến từ tài khoản của nhóm nên chưa phải kết quả đánh giá với người học. Em xin cảm ơn quý thầy cô đã lắng nghe và rất mong nhận được góp ý từ Hội đồng."*',
    ]
    return "\n".join(lines) + "\n"


def write_defense_script(
    tier1: dict[str, Any],
    sim: dict[str, Any],
    tier2: dict[str, Any],
    out_path: Path,
    tier34_check: Optional[dict[str, Any]] = None,
) -> Path:
    """Write evaluation-chapter-script.md and return its Path."""
    out_path.write_text(render_defense_script(tier1, sim, tier2, tier34_check), encoding="utf-8")
    return out_path
