"""Shared Empirical Rasch 1PL Item Calibration from live answers telemetry (BR-38 guarded)."""
import math
from typing import Any, Dict, List, Tuple

from app.db.supabase import db

MIN_VALID_ANSWERED = 5


def _fetch_chunked_answers(col: str, ids: List[str], select_cols: str, chunk_size: int = 80) -> List[Dict[str, Any]]:
    """Fetch rows in small chunks with safe PostgREST range pagination (>1000 row guard)."""
    out: List[Dict[str, Any]] = []
    for idx in range(0, len(ids), chunk_size):
        chunk = ids[idx : idx + chunk_size]
        offset = 0
        while True:
            q = db().table("answers").select(select_cols).in_(col, chunk)
            if hasattr(q, "range"):
                rows = q.range(offset, offset + 999).execute().data or []
                out.extend(rows)
                if len(rows) < 1000:
                    break
                offset += 1000
            else:
                out.extend(q.execute().data or [])
                break
    return out


def _valid_attempt_ids_for_answers(all_rows: List[Dict[str, Any]]) -> set[str] | None:
    """Return attempt_ids meeting BR-38 (>= 5 non-empty answers), or None for minimal mock fixtures without attempt_id."""
    attempt_ids = list(dict.fromkeys(str(r["attempt_id"]) for r in all_rows if r.get("attempt_id")))
    if not attempt_ids:
        return None
    has_answer_col = any("answer" in r for r in all_rows)
    if not has_answer_col:
        return None

    filled_by_attempt: Dict[str, int] = {}
    for row in _fetch_chunked_answers("attempt_id", attempt_ids, "attempt_id, answer", chunk_size=80):
        aid = str(row.get("attempt_id") or "")
        ans = row.get("answer")
        if aid and ans is not None and str(ans).strip():
            filled_by_attempt[aid] = filled_by_attempt.get(aid, 0) + 1
    return {aid for aid, cnt in filled_by_attempt.items() if cnt >= MIN_VALID_ANSWERED}


def compute_question_rasch_b(
    question_ids: List[str],
    min_responses: int = 3,
) -> Dict[str, Dict[str, Any]]:
    """Estimate item difficulty b_q = ln((1 - p_tilde) / p_tilde) excluding blank BR-38-invalid attempts."""
    unique_ids = list(dict.fromkeys(str(qid) for qid in question_ids if qid))
    if not unique_ids:
        return {}

    all_rows = _fetch_chunked_answers("question_id", unique_ids, "attempt_id, question_id, answer, is_correct", chunk_size=80)

    valid_attempts = _valid_attempt_ids_for_answers(all_rows)
    counts: Dict[str, List[int]] = {}
    for row in all_rows:
        if valid_attempts is not None and str(row.get("attempt_id") or "") not in valid_attempts:
            continue
        is_ok = row.get("is_correct")
        if is_ok is None:
            continue
        qid = str(row.get("question_id") or "")
        if not qid:
            continue
        stat = counts.setdefault(qid, [0, 0])
        stat[0] += 1
        if bool(is_ok):
            stat[1] += 1

    calibrated: Dict[str, Dict[str, Any]] = {}
    for qid, (n_q, c_q) in counts.items():
        if n_q < min_responses:
            continue
        p_tilde = (c_q + 1.0) / (n_q + 2.0)
        b_q = max(-2.5, min(2.5, math.log((1.0 - p_tilde) / p_tilde)))
        calibrated[qid] = {"b": round(b_q, 3), "n": n_q, "p": round(c_q / n_q, 3)}
    return calibrated


def compute_section_irt_delta(
    question_ids: List[str],
    min_responses: int = 3,
) -> Tuple[float, float, int]:
    """Return (avg_b, irt_band_delta, calibrated_count) for placement Rasch adjustment."""
    calibrated = compute_question_rasch_b(question_ids, min_responses=min_responses)
    if not calibrated:
        return 0.0, 0.0, 0
    avg_b = sum(float(v["b"]) for v in calibrated.values()) / len(calibrated)
    irt_delta = max(-0.5, min(0.5, avg_b * 0.35))
    return round(avg_b, 3), round(irt_delta, 3), len(calibrated)
