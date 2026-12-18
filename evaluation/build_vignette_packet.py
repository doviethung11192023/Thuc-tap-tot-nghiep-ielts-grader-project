"""Entrypoint to build the 25-vignette blind rater packet, Excel sheets, keys, and audit report.

Run from evaluation/: python build_vignette_packet.py
"""
import argparse
import json
import random
import sys
from pathlib import Path
from typing import Any, Optional

EVAL_DIR = Path(__file__).resolve().parent
if str(EVAL_DIR) not in sys.path:
    sys.path.insert(0, str(EVAL_DIR))

from vignette_catalog_loader import load_vignette_catalog  # noqa: E402
from vignette_engine_adapters import (  # noqa: E402
    normalize_recommendations, run_b1_default, run_engine_a, run_engine_b,
)
from vignette_excel_renderer import render_scoresheet_xlsx  # noqa: E402
from vignette_history_synthesizer import synthesize_scenario  # noqa: E402
from vignette_packet_renderer import render_packet_html  # noqa: E402
from vignette_scenario_specs import SCENARIO_SPECS, SEED  # noqa: E402

METHODS = ("engine_a", "engine_b", "b1")
OUT_DIR = EVAL_DIR / "data" / "vignettes"
FROZEN_SHA256 = EVAL_DIR / "data" / "vignettes_frozen_2026-12-18" / "SHA256SUMS.txt"
REPORT_PATH = EVAL_DIR / "reports" / "vignette_packet_build_report.md"


def _shuffle_mapping(seed: int) -> dict[str, str]:
    rng = random.Random(seed)
    ms = list(METHODS)
    rng.shuffle(ms)
    return dict(zip(("X", "Y", "Z"), ms))


def _jaccard(items_a: list[dict], items_b: list[dict]) -> float:
    sa = {(x.get("test_id"), tuple(x.get("parts") or [])) for x in items_a}
    sb = {(x.get("test_id"), tuple(x.get("parts") or [])) for x in items_b}
    if not sa and not sb:
        return 1.0
    return round(len(sa & sb) / len(sa | sb), 2)


def _list_sig(items: list[dict]) -> tuple:
    return tuple((x.get("kind"), x.get("skill"), x.get("test_id"), tuple(x.get("parts") or [])) for x in items)


def _rough_intent_ok(rec: dict[str, Any]) -> str:
    spec, a_raw, a_norm = rec["scenario"]["spec"], rec["raw"]["engine_a"], rec["norm"]["engine_a"]
    vid = spec["id"]
    prio_ok = a_raw.get("priority_skill") in spec["expected_skills"]
    ws_key = (a_raw.get("weak_spot") or {}).get("key")
    if vid in ("V04", "V18"):
        ok = prio_ok and any(x["kind"] == "mock_random" for x in a_norm)
    elif vid == "V12":
        ok = prio_ok and ws_key != "true_false_not_given"
    elif vid == "V14":
        ok = prio_ok and ws_key == "matching"
    elif vid == "V19":
        ok = prio_ok and ws_key == "true_false_not_given"
    else:
        ok = prio_ok
    return "Có" if ok else "Không"


def _write_build_report(records: list[dict[str, Any]], catalog_data: dict[str, Any], report_path: Path) -> None:
    main_recs = [r for r in records if not r["scenario"]["spec"]["is_practice"]]
    distinct = {m: len({_list_sig(r["norm"][m]) for r in main_recs}) for m in METHODS}
    lines = [
        "# Báo cáo build bộ 25 kịch bản đánh giá mù (Vignette Rater Packet)",
        "",
        "## 1. Kiểm tra danh mục đề thật (DB `status='published'`)",
        "",
        f"- Số lượng theo `(skill:allowed_mode)`: `{catalog_data['actual_counts']}`",
        f"- Sai lệch so với kỳ vọng: `{catalog_data['count_mismatches'] or 'Không có (khớp 100%)'}`",
        "",
        "## 2. Bảng kiểm tra 20 kịch bản chính (V01–V20)",
        "",
        "| V-id | Ý đồ | Ưu tiên A | Ưu tiên B | Ưu tiên B1 | Điểm yếu A | Điểm yếu B | Số mục (A/B/B1) | Jaccard(A,B) | Khớp ý đồ? |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for r in main_recs:
        spec = r["scenario"]["spec"]
        ra, rb, rb1 = r["raw"]["engine_a"], r["raw"]["engine_b"], r["raw"]["b1"]
        na, nb, nb1 = r["norm"]["engine_a"], r["norm"]["engine_b"], r["norm"]["b1"]
        ws_a = (ra.get("weak_spot") or {}).get("key") or "—"
        ws_b = (rb.get("roadmap") or {}).get("weakest_area") or "—"
        lines.append(
            f"| {spec['id']} | {spec['intent']} | {ra.get('priority_skill')} | {rb['roadmap']['priority_skill']} | "
            f"{rb1.get('priority_skill')} | {ws_a} | {ws_b} | {len(na)}/{len(nb)}/{len(nb1)} | "
            f"{_jaccard(na, nb):.2f} | {_rough_intent_ok(r)} |"
        )
    lines.extend([
        "",
        f"**Số danh sách khác nhau trên 20 kịch bản chính:** Engine A: **{distinct['engine_a']}/20** | Engine B: **{distinct['engine_b']}/20** | B1: **{distinct['b1']}/20**",
        "",
        "## 3. Quan sát định dạng có thể lộ phương pháp",
        "",
        "- Một phương pháp thường gợi ý theo **từng phần đề** (`Phần 1/2/3`, 10–14 câu hoặc từng task Writing) khi kỹ năng ưu tiên đã có band và có điểm yếu, đồng thời đặt `Thi thử ngẫu nhiên` ở **vị trí #1** khi còn ≤ 14 ngày tới kỳ thi.",
        "- Một phương pháp luôn gợi ý **cả đề** cho các bài luyện tập và thường đặt `Thi thử ngẫu nhiên` ở **vị trí #3** (lấp đầy cả 3 vị trí kể cả khi kho đề L/R có chế độ mock riêng).",
        "- Một phương pháp (giáo trình tuyến tính không cá nhân hoá) ghép **nhiều kỹ năng xen kẽ** (`L → R → W → S`) theo vòng và chỉ gợi ý **cả đề** theo thứ tự cố định còn lại.",
        "- Các khác biệt hình thức này là đặc trưng cấu trúc thật của từng phương pháp và được ghi nhận như giới hạn của thiết kế đánh giá mù; báo cáo không kết luận phương pháp nào tốt hơn.",
        "",
        "_Ghi chú: cột 'Khớp ý đồ?' chỉ là kiểm tra thô theo kỹ năng ưu tiên/điều kiện kịch bản; chất lượng đề xuất do người đánh giá độc lập chấm._",
    ])
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def build_all(out_dir: Path = OUT_DIR, report_path: Optional[Path] = REPORT_PATH) -> dict[str, Any]:
    """Build both Round 1 & Round 2 packets, keys, scoresheets, audit JSON, and report."""
    out_dir.mkdir(parents=True, exist_ok=True)
    cat = load_vignette_catalog()
    catalog_by_id = {t["id"]: t for t in cat["catalog_a"]}
    records, full_payload = [], []

    for idx, spec in enumerate(SCENARIO_SPECS):
        sc = synthesize_scenario(spec, idx, cat)
        raw = {"engine_a": run_engine_a(sc, cat), "engine_b": run_engine_b(sc, cat), "b1": run_b1_default(sc, cat)}
        norm = {m: normalize_recommendations(m, raw[m], cat) for m in METHODS}
        records.append({"scenario": sc, "raw": raw, "norm": norm})
        full_payload.append({
            "id": spec["id"], "is_practice": spec["is_practice"], "data_origin": spec["data_origin"],
            "intent": spec["intent"], "goal": sc["goal"], "bands": sc["bands"], "mock_pool": sc["mock_pool"],
            "attempts": sc["attempts_asc"], "lr_answers": sc["lr_answers"],
            "criterion_rows": sc["criterion_rows"], "writing_task_rows": sc["writing_task_rows"],
            "raw_outputs": raw, "normalized_outputs": norm,
        })

    r1_entries, r1_key = [], []
    for no, rec in enumerate(records, start=1):
        mp = _shuffle_mapping(SEED + 1000 + no)
        r1_entries.append({"scenario_no": no, "scenario": rec["scenario"], "blinded": {lbl: rec["norm"][m] for lbl, m in mp.items()}})
        r1_key.append({"scenario_no": no, "vignette_id": rec["scenario"]["spec"]["id"], "is_practice": rec["scenario"]["spec"]["is_practice"], "mapping": mp})

    main_records = [r for r in records if not r["scenario"]["spec"]["is_practice"]]
    r2_chosen = random.Random(SEED + 2000).sample(main_records, 5)
    r2_entries, r2_key = [], []
    for no, rec in enumerate(r2_chosen, start=1):
        mp = _shuffle_mapping(SEED + 3000 + no)
        r2_entries.append({"scenario_no": no, "scenario": rec["scenario"], "blinded": {lbl: rec["norm"][m] for lbl, m in mp.items()}})
        r2_key.append({"scenario_no": no, "vignette_id": rec["scenario"]["spec"]["id"], "mapping": mp})

    (out_dir / "vignettes_full.json").write_text(json.dumps({"catalog_counts": cat["actual_counts"], "scenarios": full_payload}, ensure_ascii=False, indent=2), encoding="utf-8")
    (out_dir / "key_round1.json").write_text(json.dumps(r1_key, ensure_ascii=False, indent=2), encoding="utf-8")
    (out_dir / "key_round2.json").write_text(json.dumps(r2_key, ensure_ascii=False, indent=2), encoding="utf-8")
    (out_dir / "rater_packet_round1.html").write_text(render_packet_html(r1_entries, catalog_by_id, len(r1_entries), round_no=1), encoding="utf-8")
    (out_dir / "rater_packet_round2.html").write_text(render_packet_html(r2_entries, catalog_by_id, len(r2_entries), round_no=2), encoding="utf-8")
    render_scoresheet_xlsx(r1_entries, str(out_dir / "rater_scoresheet_round1.xlsx"))
    render_scoresheet_xlsx(r2_entries, str(out_dir / "rater_scoresheet_round2.xlsx"))
    if report_path is not None:
        _write_build_report(records, cat, report_path)
    distinct_main = {m: len({_list_sig(r["norm"][m]) for r in main_records}) for m in METHODS}
    return {"n_scenarios": len(records), "n_round2": len(r2_entries), "distinct_main": distinct_main}


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="Build 25-vignette blind rater packet")
    ap.add_argument("--force", action="store_true", help="Allow overwriting data/vignettes/ when frozen snapshot exists")
    ap.add_argument("--out-dir", type=Path, default=OUT_DIR)
    args = ap.parse_args()
    target = args.out_dir.resolve()
    if target == OUT_DIR.resolve() and FROZEN_SHA256.exists() and not args.force:
        print(
            "Từ chối ghi đè data/vignettes/: packet đã gửi người chấm, ghi đè sẽ phá ghép cặp vòng 1–2. "
            "Dùng --force nếu thực sự muốn dựng lại."
        )
        return 2
    report_path = REPORT_PATH if target == OUT_DIR.resolve() else None
    res = build_all(out_dir=target, report_path=report_path)
    print(f"Built vignette packets: {res['n_scenarios']} round1, {res['n_round2']} round2. Distinct(20 main): {res['distinct_main']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
