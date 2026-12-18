"""Self-contained A4-printable HTML renderer for blinded vignette rater packets.

Formats learner profiles and X/Y/Z recommendation lists in Vietnamese with zero
external assets, no item difficulty metadata, and strict exclusion of leaking terms.
"""
import html
from collections import defaultdict
from typing import Any

R1_INTRO = [
    'Bạn sẽ xem 25 hồ sơ người học IELTS <strong>giả định</strong>. Mỗi hồ sơ có 3 danh sách gợi ý "các bài nên làm tiếp theo", gọi là X, Y, Z.',
    "Với <strong>mỗi danh sách</strong>, chấm 1–5 cho 6 tiêu chí (1 = rất kém, 5 = rất tốt):",
]
R1_CRITERIA = [
    "<strong>Phù hợp:</strong> nhắm đúng nhu cầu hiện tại của người học?",
    "<strong>Cá nhân hoá:</strong> dựa trên dữ liệu riêng của người này, chứ không phải ai cũng nhận như vậy?",
    "<strong>Trình tự:</strong> thứ tự các bài hợp lý?",
    "<strong>Đầy đủ:</strong> không bỏ sót nhu cầu quan trọng (ví dụ sắp thi mà chưa thi thử)?",
    "<strong>Khả thi:</strong> làm được trong thời gian còn lại?",
    "<strong>Hướng mục tiêu:</strong> đưa người học tới band mục tiêu?",
]
R1_FOOTER = [
    "Sau đó chọn <strong>1 danh sách tốt nhất</strong> cho hồ sơ đó và ghi một câu lý do.",
    "Packet không có thông tin độ khó của từng đề; hãy chấm dựa trên thông tin đang có.",
    "5 hồ sơ đầu là <strong>luyện tập</strong> để quen cách chấm. Không cần tra cứu thêm và không bàn với ai. Nếu phân vân, chọn theo cảm nhận chuyên môn của bạn.",
]
R2_PARA = (
    "Bạn sẽ xem 5 hồ sơ người học IELTS <strong>giả định</strong>, mỗi hồ sơ có 3 danh sách gợi ý X, Y, Z. "
    "Cách chấm giống lần trước: chấm 1–5 cho 6 tiêu chí (Phù hợp, Cá nhân hoá, Trình tự, Đầy đủ, Khả thi, Hướng mục tiêu), "
    "chọn 1 danh sách tốt nhất và ghi một câu lý do. Không có hồ sơ luyện tập. Không xem lại bài chấm lần trước."
)
QT_LABELS = {
    "true_false_not_given": "True/False/Not Given", "matching": "Matching",
    "completion": "Completion", "multiple_choice": "Multiple Choice", "short_answer": "Short Answer",
}
SKILLS = ("listening", "reading", "writing", "speaking")
CSS = """
@page { size: A4; margin: 10mm 12mm; }
* { box-sizing: border-box; }
body { font-family: "Segoe UI", Arial, sans-serif; color: #111827; font-size: 11px; line-height: 1.4; margin: 0; background: #f3f4f6; }
.page { width: 190mm; min-height: 270mm; margin: 8px auto; background: #fff; padding: 12px 16px; border: 1px solid #d1d5db; page-break-after: always; }
.page:last-child { page-break-after: auto; }
.hdr { display: flex; justify-content: space-between; align-items: center; border-bottom: 2px solid #1f2937; padding-bottom: 5px; margin-bottom: 8px; }
.hdr h1 { font-size: 15px; margin: 0; }
.badge-prac { background: #e5e7eb; color: #374151; font-weight: 700; padding: 2px 8px; border-radius: 4px; font-size: 10px; }
.grid2 { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; margin-bottom: 8px; }
.box { border: 1px solid #d1d5db; border-radius: 4px; padding: 6px 8px; margin-bottom: 7px; }
.box h2 { font-size: 11.5px; margin: 0 0 4px 0; color: #1f2937; border-bottom: 1px solid #e5e7eb; padding-bottom: 2px; }
table { width: 100%; border-collapse: collapse; font-size: 10.5px; }
th, td { border: 1px solid #e5e7eb; padding: 2px 5px; text-align: left; }
th { background: #f9fafb; font-weight: 600; }
.lists { display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px; margin-top: 6px; }
.card { border: 1px solid #9ca3af; border-radius: 4px; padding: 6px 8px; background: #fafafa; }
.card h3 { margin: 0 0 5px 0; font-size: 12px; color: #111827; border-bottom: 1px solid #d1d5db; padding-bottom: 3px; }
.item { margin-bottom: 6px; padding-bottom: 5px; border-bottom: 1px dashed #e5e7eb; }
.item:last-child { border-bottom: none; margin-bottom: 0; padding-bottom: 0; }
.muted { color: #6b7280; font-size: 10px; }
.guide { font-size: 13px; line-height: 1.6; padding: 24px 28px; }
.guide ol { padding-left: 22px; }
@media print { body { background: #fff; } .page { border: none; margin: 0; width: auto; min-height: auto; padding: 0; } }
"""


def _esc(val: Any) -> str:
    return html.escape(str(val))


def _lr_summary_rows(lr_answers: list[dict]) -> str:
    stats: dict[tuple[str, str], list[int]] = defaultdict(lambda: [0, 0])
    for a in lr_answers:
        k = (a["skill"], a["question_type"])
        stats[k][0] += 1 if a["is_correct"] else 0
        stats[k][1] += 1
    if not stats:
        return '<tr><td colspan="4" class="muted">Chưa có câu trả lời L/R</td></tr>'
    return "".join(
        f"<tr><td>{sk.capitalize()}</td><td>{_esc(QT_LABELS.get(qt, qt))}</td><td>{c}/{n} ({round(c/n*100)}%)</td><td>{n}</td></tr>"
        for (sk, qt), (c, n) in sorted(stats.items())
    )


def _ws_summary_rows(criterion_rows: list[dict]) -> str:
    out = []
    for sk in ("writing", "speaking"):
        sub = [r for r in criterion_rows if r["skill"] == sk]
        if not sub:
            continue
        by_att_code: dict[str, dict[str, list[float]]] = defaultdict(lambda: defaultdict(list))
        dates: dict[str, str] = {}
        for r in sub:
            by_att_code[r["attempt_id"]][r["code"]].append(r["band"])
            dates[r["attempt_id"]] = r["submitted_at"]
        ordered = sorted(by_att_code, key=lambda aid: dates[aid])
        latest_id, first_id = ordered[-1], ordered[0]
        parts = []
        for code in sorted(by_att_code[latest_id]):
            lat = sum(by_att_code[latest_id][code]) / len(by_att_code[latest_id][code])
            fst = sum(by_att_code[first_id][code]) / len(by_att_code[first_id][code])
            arrow = "tăng" if lat - fst >= 0.25 else ("giảm" if fst - lat >= 0.25 else "ổn định")
            parts.append(f"{code}: {lat:.1f} ({arrow})")
        out.append(f"<div><strong>{sk.capitalize()}:</strong> {_esc(', '.join(parts))}</div>")
    return "".join(out) or '<div class="muted">Chưa có bài Writing/Speaking được chấm</div>'


def _recent_attempts_rows(attempts_desc: list[dict], catalog_by_id: dict[str, dict]) -> str:
    if not attempts_desc:
        return '<tr><td colspan="4" class="muted">Chưa làm bài nào</td></tr>'
    rows = []
    for a in attempts_desc[:5]:
        dt = str(a.get("submitted_at") or "")[:10]
        mode = "Thi thử" if a.get("mode") == "mock" else "Luyện tập"
        band = f"Band {a['band']:.1f}" if a.get("band") else "—"
        title = _esc((catalog_by_id.get(a["test_id"]) or {}).get("title", ""))
        rows.append(f"<tr><td>{dt}</td><td>{a['skill'].capitalize()} ({title})</td><td>{mode}</td><td>{band}</td></tr>")
    return "".join(rows)


def _item_detail_line(it: dict, catalog_by_id: dict[str, dict]) -> str:
    if it["kind"] == "mock_random":
        return ""
    if it.get("n_questions"):
        qcounts = ", ".join(f"{QT_LABELS.get(k, k)}: {v}" for k, v in sorted((it.get("question_type_counts") or {}).items()))
        return f"<div><strong>Số câu:</strong> {it['n_questions']} ({_esc(qcounts)})</div>"
    secs = (catalog_by_id.get(it.get("test_id") or "") or {}).get("sections", [])
    if it.get("parts"):
        secs = [s for s in secs if s["order_no"] in it["parts"]]
    if it["skill"] == "writing" and secs:
        desc = ", ".join(
            f"{'Task 1' if s.get('task_type') == 'task1' else 'Task 2'}{(' (' + s['prompt_category'] + ')') if s.get('prompt_category') else ''}"
            for s in secs
        )
        return f"<div><strong>Dạng đề:</strong> {_esc(desc)}</div>"
    if it["skill"] == "speaking" and secs:
        return f"<div><strong>Số phần:</strong> {len(secs)} phần</div>"
    return ""


def _rec_list_html(label: str, items: list[dict], catalog_by_id: dict[str, dict]) -> str:
    if not items:
        return f'<div class="card"><h3>Danh sách {label}</h3><p class="muted">Không có gợi ý</p></div>'
    blocks = []
    for it in items:
        kind_txt = "Thi thử ngẫu nhiên" if it["kind"] == "mock_random" else (
            f"Phần {', '.join(map(str, it['parts']))}" if it["kind"] == "test_part" else "Cả đề"
        )
        blocks.append(
            f'<div class="item"><div><strong>#{it["rank"]} • {kind_txt}</strong> • {it["skill"].capitalize()}</div>'
            f'<div>{_esc(it["test_title"])}</div>{_item_detail_line(it, catalog_by_id)}</div>'
        )
    return f'<div class="card"><h3>Danh sách {label}</h3>{"".join(blocks)}</div>'


def render_packet_html(entries: list[dict[str, Any]], catalog_by_id: dict[str, dict],
                       total_count: int, round_no: int = 1) -> str:
    """Render self-contained printable A4 HTML packet for Round 1 or Round 2."""
    if round_no == 2:
        guide = f'<div class="page guide"><h1>Hướng dẫn chấm</h1><p>{R2_PARA}</p></div>'
    else:
        guide = (
            '<div class="page guide"><h1>Hướng dẫn chấm</h1>'
            + "".join(f"<p>{p}</p>" for p in R1_INTRO)
            + "<ol>" + "".join(f"<li>{c}</li>" for c in R1_CRITERIA) + "</ol>"
            + "".join(f"<p>{p}</p>" for p in R1_FOOTER) + "</div>"
        )
    pages = [guide]
    for e in entries:
        sc, bands, g = e["scenario"], e["scenario"]["bands"], e["scenario"]["goal"]
        spec = sc["spec"]
        badge = '<span class="badge-prac">LUYỆN TẬP, không tính</span>' if spec["is_practice"] else ""
        band_rows = []
        for s in SKILLS:
            b = bands[s]
            src_vi = "thi thử" if b["source"] == "mock" else "luyện tập"
            cur_txt = f"{b['band']:.1f} ({b['attempts_used']} bài {src_vi})" if b["band"] is not None else "chưa có"
            band_rows.append(f"<tr><td>{s.capitalize()}</td><td>{g[f'target_{s}']:.1f}</td><td>{cur_txt}</td></tr>")
        lists_html = "".join(_rec_list_html(lbl, e["blinded"][lbl], catalog_by_id) for lbl in ("X", "Y", "Z"))
        pages.append(
            f'<div class="page"><div class="hdr"><h1>Hồ sơ số {e["scenario_no"]} / {total_count}</h1>{badge}</div>'
            f'<div class="box"><strong>Mục tiêu Overall:</strong> {g["target_overall"]:.1f} &nbsp;|&nbsp; '
            f'<strong>Số ngày tới kỳ thi:</strong> {spec["goal"]["exam_days"]} ngày</div>'
            f'<div class="grid2"><div class="box"><h2>Band mục tiêu &amp; hiện tại</h2>'
            f'<table><tr><th>Kỹ năng</th><th>Mục tiêu</th><th>Hiện tại</th></tr>{"".join(band_rows)}</table></div>'
            f'<div class="box"><h2>5 bài làm gần nhất</h2>'
            f'<table><tr><th>Ngày</th><th>Kỹ năng &amp; Đề</th><th>Chế độ</th><th>Kết quả</th></tr>'
            f'{_recent_attempts_rows(sc["attempts_desc"], catalog_by_id)}</table></div></div>'
            f'<div class="grid2"><div class="box"><h2>Tỉ lệ đúng L/R theo dạng câu</h2>'
            f'<table><tr><th>Kỹ năng</th><th>Dạng câu</th><th>Đúng</th><th>Số câu</th></tr>'
            f'{_lr_summary_rows(sc["lr_answers"])}</table></div>'
            f'<div class="box"><h2>Tiêu chí W/S gần nhất &amp; xu hướng</h2>{_ws_summary_rows(sc["criterion_rows"])}</div></div>'
            f'<div class="lists">{lists_html}</div></div>'
        )
    return f'<!DOCTYPE html><html lang="vi"><head><meta charset="utf-8"><title>Hồ sơ đánh giá</title><style>{CSS}</style></head><body>{"".join(pages)}</body></html>'
