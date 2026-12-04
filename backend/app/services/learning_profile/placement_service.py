"""Quick Placement Assessment Engine (~10-12 min L+R mini-section diagnostic + Empirical Rasch IRT calibration)."""
import math
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from app.core.domain_errors import InvalidRequestError, NotFoundError
from app.db.supabase import db
from app.services.learning_profile.baseline_service import (
    compute_placement_eligibility,
    get_placement_config_cached,
    lock_verified_baseline,
)
from app.services.learning_profile.common import get_learner_goal, round_to_ielts_band
from app.services.learning_profile.rasch_calibration import compute_section_irt_delta
from app.services.listening_reading.lr_grading_service import grade_lr_sections, lookup_band
from app.services.listening_reading.lr_test_content import build_lr_sections, load_lr_question_keys, load_lr_test, lr_part


def _find_optional_ws_links() -> Dict[str, Optional[Dict[str, Any]]]:
    """Return optional published Writing & Speaking tests (preferring is_placement=True) for deeper diagnosis."""
    rows = (
        db()
        .table("tests")
        .select("id, title, skill, duration_minutes, is_placement, allowed_mode")
        .eq("status", "published")
        .in_("skill", ["writing", "speaking"])
        .in_("allowed_mode", ["practice", "both"])
        .order("is_placement", desc=True)
        .order("created_at", desc=True)
        .execute()
        .data
        or []
    )
    out: Dict[str, Optional[Dict[str, Any]]] = {"writing": None, "speaking": None}
    for row in rows:
        sk = str(row.get("skill") or "").lower()
        if sk in out and out[sk] is None:
            out[sk] = {
                "id": row["id"],
                "title": row["title"],
                "skill": sk,
                "duration_minutes": row.get("duration_minutes") or (60 if sk == "writing" else 15),
                "is_placement": bool(row.get("is_placement", False)),
                "url": f"/test-practice/{sk}/{row['id']}?mode=practice",
            }
    return out


def _pick_section_for_skill(skill: str, target_q: int) -> tuple[Dict[str, Any], Dict[str, Any], Dict[str, Any]]:
    """Select best published Practice/Both test & 1 section (preferring is_placement=True and balanced Part 1/2)."""
    candidates = (
        db()
        .table("tests")
        .select("id, title, skill, duration_minutes, is_placement, allowed_mode")
        .eq("status", "published")
        .eq("skill", skill)
        .in_("allowed_mode", ["practice", "both"])
        .order("is_placement", desc=True)
        .order("created_at", desc=True)
        .limit(8)
        .execute()
        .data
        or []
    )
    best_tuple: Optional[tuple[tuple[int, int, int], Dict[str, Any], Dict[str, Any]]] = None
    for idx, t in enumerate(candidates):
        full_test = load_lr_test(t["id"])
        if not full_test:
            continue
        for sec in full_test.get("sections") or []:
            groups = lr_part(sec).get("question_groups") or []
            q_cnt = sum(len(g.get("questions") or []) for g in groups)
            if q_cnt < 5:
                continue
            has_media = bool(lr_part(sec).get("audio_key")) if skill == "listening" else bool(lr_part(sec).get("passage"))
            if not has_media:
                continue
            order_no = int(sec.get("order_no") or 1)
            order_penalty = 0 if order_no in (1, 2) else 1
            rank = (0 if t.get("is_placement") else 1, abs(q_cnt - target_q) + order_penalty, idx)
            if best_tuple is None or rank < best_tuple[0]:
                best_tuple = (rank, full_test, sec)
        if best_tuple is not None and t.get("is_placement"):
            break

    if best_tuple is None:
        raise NotFoundError(f"Chưa có đề {skill.capitalize()} phù hợp để tạo Placement Test")

    _, test_obj, sec_obj = best_tuple
    safe_sections = build_lr_sections(test_obj, with_keys=False, only_sections={sec_obj["id"]})
    if not safe_sections:
        raise NotFoundError(f"Không thể trích xuất phần thi {skill.capitalize()}")
    safe_sec = {**safe_sections[0], "test_id": test_obj["id"], "test_title": test_obj["title"], "skill": skill}
    return test_obj, sec_obj, safe_sec


def _count_answered(sec: Dict[str, Any], raw_answers: Dict[str, Any]) -> tuple[int, List[str], Dict[str, str]]:
    qids: List[str] = []
    qtype_map: Dict[str, str] = {}
    answered = 0
    for g in lr_part(sec).get("question_groups") or []:
        qt = str(g.get("question_type") or "other")
        for q in g.get("questions") or []:
            qid = str(q["id"])
            qnum = str(q["number"])
            qids.append(qid)
            qtype_map[qid] = qt
            val = raw_answers.get(qid, raw_answers.get(qnum))
            if isinstance(val, (list, tuple, set)):
                if any(str(v).strip() for v in val):
                    answered += 1
            elif val is not None and str(val).strip():
                answered += 1
    return answered, qids, qtype_map


def _grade_placement_skill(
    skill: str,
    sec: Dict[str, Any],
    answers: Dict[str, Any],
    keys: Dict[str, List[Any]],
) -> Dict[str, Any]:
    rows, raw, total = grade_lr_sections([sec], answers, keys)
    scaled_40 = min(40, max(0, round((raw / max(total, 1)) * 40)))
    base_band = lookup_band(skill, scaled_40)
    if base_band is None:
        base_band = round_to_ielts_band(max(1.0, min(9.0, 1.0 + (scaled_40 / 40.0) * 8.0)))
    qids = [r["question_id"] for r in rows]
    avg_b, irt_delta, calibrated_n = compute_section_irt_delta(qids, min_responses=3)
    if raw == 0:
        final_band = 1.0
        irt_delta = 0.0
    else:
        final_band = max(1.0, min(9.0, round_to_ielts_band(base_band + irt_delta)))
    return {
        "rows": rows,
        "raw": raw,
        "total": total,
        "scaled_40": scaled_40,
        "base_band": float(base_band),
        "avg_b": avg_b,
        "irt_delta": irt_delta,
        "calibrated_questions": calibrated_n,
        "band": final_band,
    }


def get_placement_status(user_id: str) -> Dict[str, Any]:
    cfg = get_placement_config_cached()
    goal = get_learner_goal(user_id)
    can_retake, next_retake_at, latest = compute_placement_eligibility(user_id, goal, cfg)
    ws_links = _find_optional_ws_links()
    return {
        "enabled": bool(cfg.get("enabled", True)),
        "config": cfg,
        "baseline": {
            "input_band": goal.get("input_band"),
            "baseline_source": goal.get("baseline_source", "unmeasured"),
            "baseline_verified_at": goal.get("baseline_verified_at"),
            "listening": goal.get("baseline_listening"),
            "reading": goal.get("baseline_reading"),
            "writing": goal.get("baseline_writing"),
            "speaking": goal.get("baseline_speaking"),
        },
        "can_retake": can_retake,
        "next_retake_at": next_retake_at,
        "latest_session": latest,
        "optional_writing_test": ws_links["writing"],
        "optional_speaking_test": ws_links["speaking"],
    }


def start_placement_session(user_id: str) -> Dict[str, Any]:
    cfg = get_placement_config_cached()
    if not cfg.get("enabled", True):
        raise InvalidRequestError("Kiểm tra đầu vào nhanh hiện đang tạm tắt bởi Quản trị viên")
    goal = get_learner_goal(user_id)
    can_retake, next_retake_at, _ = compute_placement_eligibility(user_id, goal, cfg)
    if not can_retake:
        raise InvalidRequestError(
            f"Bạn đã hoàn thành Placement Test gần đây. Vui lòng thử lại sau {str(next_retake_at)[:10]} hoặc tiếp tục luyện để hệ thống cập nhật band."
        )

    l_test, l_sec, safe_l = _pick_section_for_skill("listening", int(cfg.get("listening_questions_target", 10)))
    r_test, r_sec, safe_r = _pick_section_for_skill("reading", int(cfg.get("reading_questions_target", 13)))
    l_total = sum(len(q.get("questions") or []) for q in lr_part(l_sec).get("question_groups") or [])
    r_total = sum(len(q.get("questions") or []) for q in lr_part(r_sec).get("question_groups") or [])

    row = (
        db()
        .table("placement_sessions")
        .insert({
            "learner_id": user_id,
            "status": "in_progress",
            "listening_test_id": l_test["id"],
            "listening_section_id": l_sec["id"],
            "reading_test_id": r_test["id"],
            "reading_section_id": r_sec["id"],
            "listening_total": l_total,
            "reading_total": r_total,
        })
        .execute()
        .data
    )
    if not row:
        raise RuntimeError("Không thể khởi tạo phiên Placement Test")
    return {
        "session_id": row[0]["id"],
        "duration_minutes": int(cfg.get("duration_minutes", 12)),
        "min_answered_ratio": float(cfg.get("min_answered_ratio", 0.5)),
        "listening_section": safe_l,
        "reading_section": safe_r,
    }


def submit_placement_session(
    user_id: str,
    session_id: str,
    listening_answers: Dict[str, Any],
    reading_answers: Dict[str, Any],
    time_spent_sec: Optional[int] = None,
) -> Dict[str, Any]:
    rows = db().table("placement_sessions").select("*").eq("id", session_id).eq("learner_id", user_id).limit(1).execute().data or []
    if not rows:
        raise NotFoundError("Phiên kiểm tra đầu vào không tồn tại")
    session = rows[0]
    ws_links = _find_optional_ws_links()
    if session.get("status") == "completed":
        return {
            "session_id": session["id"],
            "status": "completed",
            "listening_band": session.get("listening_band"),
            "reading_band": session.get("reading_band"),
            "overall_band": session.get("overall_band"),
            "listening_raw": session.get("listening_raw"),
            "listening_total": session.get("listening_total"),
            "reading_raw": session.get("reading_raw"),
            "reading_total": session.get("reading_total"),
            "irt_theta": session.get("irt_theta"),
            "breakdown": session.get("breakdown") or {},
            "completed_at": session.get("completed_at"),
            "optional_writing_test": ws_links["writing"],
            "optional_speaking_test": ws_links["speaking"],
        }

    l_test = load_lr_test(str(session["listening_test_id"]))
    r_test = load_lr_test(str(session["reading_test_id"]))
    l_sec = next((s for s in (l_test or {}).get("sections") or [] if s["id"] == session["listening_section_id"]), None)
    r_sec = next((s for s in (r_test or {}).get("sections") or [] if s["id"] == session["reading_section_id"]), None)
    if not l_sec or not r_sec:
        raise NotFoundError("Nội dung đề kiểm tra đầu vào không còn khả dụng")

    l_answered, l_qids, l_qtypes = _count_answered(l_sec, listening_answers)
    r_answered, r_qids, r_qtypes = _count_answered(r_sec, reading_answers)
    total_q = max(1, len(l_qids) + len(r_qids))
    cfg = get_placement_config_cached()
    min_ratio = float(cfg.get("min_answered_ratio", 0.5))
    if (l_answered + r_answered) / total_q < min_ratio:
        req_count = math.ceil(total_q * min_ratio)
        raise InvalidRequestError(
            f"Vui lòng trả lời tối thiểu {req_count}/{total_q} câu ({round(min_ratio * 100)}%) để hệ thống đo trình độ chính xác"
        )

    key_rows = load_lr_question_keys(l_qids + r_qids)
    keys = {qid: row.get("accepted_answers") or [] for qid, row in key_rows.items()}
    l_res = _grade_placement_skill("listening", l_sec, listening_answers, keys)
    r_res = _grade_placement_skill("reading", r_sec, reading_answers, keys)

    overall_band = round_to_ielts_band((l_res["band"] + r_res["band"]) / 2.0)
    tot_raw = l_res["raw"] + r_res["raw"]
    irt_theta = round(
        max(-4.0, min(4.0, (l_res["avg_b"] + r_res["avg_b"]) / 2.0 + math.log(max(tot_raw, 0.5) / max(total_q - tot_raw, 0.5)))),
        2,
    )

    qt_stats: Dict[str, List[int]] = {}
    qtype_all = {**l_qtypes, **r_qtypes}
    for row in l_res["rows"] + r_res["rows"]:
        qt = qtype_all.get(row["question_id"], "other")
        st = qt_stats.setdefault(qt, [0, 0])
        st[0] += 1
        if row["is_correct"]:
            st[1] += 1
    weak_qtypes = sorted(
        [{"question_type": qt, "correct": c, "total": t, "accuracy": round(c / max(1, t) * 100)} for qt, (t, c) in qt_stats.items()],
        key=lambda x: (x["accuracy"], -x["total"]),
    )

    now_iso = datetime.now(timezone.utc).isoformat()
    breakdown = {
        "time_spent_sec": time_spent_sec,
        "listening": {k: l_res[k] for k in ("raw", "total", "scaled_40", "base_band", "avg_b", "irt_delta", "calibrated_questions", "band")},
        "reading": {k: r_res[k] for k in ("raw", "total", "scaled_40", "base_band", "avg_b", "irt_delta", "calibrated_questions", "band")},
        "question_type_breakdown": weak_qtypes,
    }
    db().table("placement_sessions").update({
        "status": "completed",
        "listening_raw": l_res["raw"],
        "listening_total": l_res["total"],
        "listening_band": l_res["band"],
        "reading_raw": r_res["raw"],
        "reading_total": r_res["total"],
        "reading_band": r_res["band"],
        "overall_band": overall_band,
        "irt_theta": irt_theta,
        "breakdown": breakdown,
        "completed_at": now_iso,
    }).eq("id", session_id).execute()

    lock_verified_baseline(
        user_id,
        overall_band=overall_band,
        source="placement_test",
        skill_bands={"listening": l_res["band"], "reading": r_res["band"]},
    )
    return {
        "session_id": session_id,
        "status": "completed",
        "listening_band": l_res["band"],
        "reading_band": r_res["band"],
        "overall_band": overall_band,
        "listening_raw": l_res["raw"],
        "listening_total": l_res["total"],
        "reading_raw": r_res["raw"],
        "reading_total": r_res["total"],
        "irt_theta": irt_theta,
        "breakdown": breakdown,
        "completed_at": now_iso,
        "optional_writing_test": ws_links["writing"],
        "optional_speaking_test": ws_links["speaking"],
    }
