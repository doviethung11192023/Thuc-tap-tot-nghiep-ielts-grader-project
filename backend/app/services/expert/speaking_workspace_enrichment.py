"""Làm giàu workspace chấm Speaking cho Expert từ grading_runs và speech_metrics."""
import re
from typing import Any

from app.services.speaking.speaking_grading_service import CRITERION_CODES


def _norm_q(text: str | None) -> str:
    return re.sub(r"\s+", " ", (text or "").lower()).strip()


def extract_change_reason(assignment: dict[str, Any] | None, expert_eval: dict[str, Any] | None) -> str:
    """Đọc change_reason từ detail_json (draft) hoặc review_assignments.note."""
    detail = (expert_eval or {}).get("detail_json")
    if isinstance(detail, dict) and isinstance(detail.get("change_reason"), str):
        return detail["change_reason"]
    note = str((assignment or {}).get("note") or "")
    match = re.search(r"CHANGE_REASON:\s*(.+?)(?:\s*\|\s*STUDY_TIP:|$)", note)
    return match.group(1).strip() if match else ""


def _load_speech_metrics_map(conn: Any, response_ids: list[str]) -> dict[str, dict[str, float]]:
    if not response_ids:
        return {}
    rows = (
        conn.table("speech_metrics")
        .select("response_id, name, value")
        .in_("response_id", response_ids)
        .execute()
        .data
        or []
    )
    grouped: dict[str, dict[str, float]] = {}
    for row in rows:
        rid = row.get("response_id")
        name = row.get("name")
        val = row.get("value")
        if rid and name and val is not None:
            grouped.setdefault(rid, {})[name] = float(val)
    return grouped


def _load_latest_ai_run_output(conn: Any, ai_eval_id: str | None) -> dict[str, Any]:
    if not ai_eval_id:
        return {}
    rows = (
        conn.table("grading_runs")
        .select("output")
        .eq("evaluation_id", ai_eval_id)
        .eq("status", "done")
        .order("started_at", desc=True)
        .limit(1)
        .execute()
        .data
        or []
    )
    if not rows:
        rows = (
            conn.table("grading_runs")
            .select("output")
            .eq("evaluation_id", ai_eval_id)
            .order("started_at", desc=True)
            .limit(1)
            .execute()
            .data
            or []
        )
    out = rows[0].get("output") if rows else None
    return out if isinstance(out, dict) else {}


def enrich_speaking_workspace(
    conn: Any,
    audio_items: list[dict[str, Any]],
    ai_eval_id: str | None,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """
    Bổ sung metrics, edits, strengths, pronunciation_hints, analysis vào từng câu Speaking
    và trả về speaking_ai_context cho Right Pane + Overall/Pronunciation Evidence.
    """
    response_ids = [item["response_id"] for item in audio_items if item.get("response_id")]
    metrics_by_resp = _load_speech_metrics_map(conn, response_ids)
    run_output = _load_latest_ai_run_output(conn, ai_eval_id)

    resp_output_map = {
        row["response_id"]: row
        for row in (run_output.get("responses") or [])
        if isinstance(row, dict) and row.get("response_id")
    }
    parts_raw = run_output.get("parts") if isinstance(run_output.get("parts"), dict) else {}

    part_answer_lookup: dict[int, dict[str, dict[str, Any]]] = {}
    part_summary_lookup: dict[int, str] = {}
    part_answers_ordered: dict[int, list[dict[str, Any]]] = {}

    for part_key, part_val in parts_raw.items():
        if not isinstance(part_val, dict):
            continue
        match = re.search(r"(\d+)", str(part_key))
        part_no = int(match.group(1)) if match else 1
        if part_val.get("part_summary"):
            part_summary_lookup[part_no] = str(part_val["part_summary"])
        answers_list = [a for a in (part_val.get("answers") or []) if isinstance(a, dict)]
        part_answers_ordered[part_no] = answers_list
        by_q = part_answer_lookup.setdefault(part_no, {})
        for ans in answers_list:
            nq = _norm_q(ans.get("question"))
            if nq:
                by_q[nq] = ans

    part_seen_idx: dict[int, int] = {}
    enriched_items: list[dict[str, Any]] = []
    for item in audio_items:
        rid = item["response_id"]
        part_no = int(item.get("part_number") or 1)
        idx_in_part = part_seen_idx.get(part_no, 0)
        part_seen_idx[part_no] = idx_in_part + 1

        resp_out = resp_output_map.get(rid) or {}
        resp_metrics = resp_out.get("metrics") if isinstance(resp_out.get("metrics"), dict) else {}
        merged_metrics = {**metrics_by_resp.get(rid, {}), **resp_metrics}

        nq = _norm_q(item.get("prompt"))
        analysis = part_answer_lookup.get(part_no, {}).get(nq)
        if analysis is None:
            ordered = part_answers_ordered.get(part_no) or []
            if not nq and idx_in_part < len(ordered):
                analysis = ordered[idx_in_part]

        enriched_items.append({
            **item,
            "metrics": merged_metrics,
            "edits": resp_out.get("edits") or [],
            "strengths": resp_out.get("strengths") or [],
            "pronunciation_hints": resp_out.get("pronunciation_hints") or [],
            "analysis": analysis,
            "part_summary": part_summary_lookup.get(part_no),
        })

    raw_criteria = run_output.get("criteria") if isinstance(run_output.get("criteria"), dict) else {}
    criteria_detail = {
        CRITERION_CODES[k]: v
        for k, v in raw_criteria.items()
        if k in CRITERION_CODES and isinstance(v, dict)
    }

    speaking_ai_context = {
        "speech_metrics": run_output.get("speech_metrics"),
        "pronunciation": run_output.get("pronunciation"),
        "coverage": run_output.get("coverage"),
        "intelligibility": run_output.get("intelligibility"),
        "length": run_output.get("length"),
        "parts": parts_raw,
        "overall": run_output.get("overall"),
        "criteria_detail": criteria_detail,
    }
    return enriched_items, speaking_ai_context
