"""Empirical Rasch 1PL & Attempt-Band Test Difficulty Calibrator for Admin CMS (/admin/tests)."""
from typing import Any, Dict, List

from app.core.domain_errors import InvalidRequestError
from app.db.supabase import db
from app.services.admin.staff_accounts import write_audit
from app.services.learning_profile.common import clear_all_profile_cache
from app.services.learning_profile.rasch_calibration import compute_question_rasch_b

VALID_DIFFICULTIES = ("easy", "medium", "hard")


def _difficulty_from_rasch(avg_b: float) -> str:
    if avg_b < -0.45:
        return "easy"
    if avg_b > 0.45:
        return "hard"
    return "medium"


def _difficulty_from_band(avg_band: float) -> str:
    if avg_band >= 6.5:
        return "easy"
    if avg_band < 5.0:
        return "hard"
    return "medium"


def compute_difficulty_suggestions() -> Dict[str, Any]:
    """Compute Rasch 1PL (L/R answers) + empirical band (W/S fallback) difficulty suggestions for published tests."""
    tests = (
        db()
        .table("tests")
        .select("id, title, skill, difficulty, is_placement, allowed_mode")
        .eq("status", "published")
        .order("skill")
        .order("title")
        .execute()
        .data
        or []
    )
    test_ids = [t["id"] for t in tests]
    qids_by_test: Dict[str, List[str]] = {tid: [] for tid in test_ids}

    lr_ids = [t["id"] for t in tests if str(t.get("skill") or "").lower() in ("listening", "reading")]
    if lr_ids:
        secs = db().table("sections").select("id, test_id, kind").in_("test_id", lr_ids).eq("kind", "lr").execute().data or []
        sec_to_test = {s["id"]: s["test_id"] for s in secs}
        if secs:
            grps = (
                db()
                .table("question_groups")
                .select("lr_section_id, questions(id)")
                .in_("lr_section_id", [s["id"] for s in secs])
                .execute()
                .data
                or []
            )
            for g in grps:
                tid = sec_to_test.get(g.get("lr_section_id"))
                if not tid:
                    continue
                for q in g.get("questions") or []:
                    if q.get("id"):
                        qids_by_test[tid].append(str(q["id"]))

    all_qids = [qid for qlist in qids_by_test.values() for qid in qlist]
    rasch_map = compute_question_rasch_b(all_qids, min_responses=3)

    bands_by_test: Dict[str, List[float]] = {}
    if test_ids:
        att_rows = (
            db()
            .table("attempt_results")
            .select("test_id, band")
            .in_("test_id", test_ids)
            .eq("status", "scored")
            .execute()
            .data
            or []
        )
        for ar in att_rows:
            if ar.get("band") is not None and float(ar["band"]) > 0 and ar.get("test_id"):
                bands_by_test.setdefault(str(ar["test_id"]), []).append(float(ar["band"]))

    items: List[Dict[str, Any]] = []
    counts = {"easy": 0, "medium": 0, "hard": 0}
    needs_change_count = 0

    for t in tests:
        tid = str(t["id"])
        cur_diff = str(t.get("difficulty") or "medium").lower()
        if cur_diff not in counts:
            cur_diff = "medium"
        counts[cur_diff] += 1

        t_qids = qids_by_test.get(tid) or []
        cal_stats = [rasch_map[qid] for qid in t_qids if qid in rasch_map]
        emp_bands = bands_by_test.get(tid) or []

        avg_b: float | None = None
        avg_band: float | None = None
        if len(cal_stats) >= 3:
            avg_b = round(sum(float(s["b"]) for s in cal_stats) / len(cal_stats), 3)
            suggested = _difficulty_from_rasch(avg_b)
            signal_source = "rasch_irt"
            sample_size = sum(int(s["n"]) for s in cal_stats)
        elif len(emp_bands) >= 3:
            avg_band = round(sum(emp_bands) / len(emp_bands), 2)
            suggested = _difficulty_from_band(avg_band)
            signal_source = "attempt_band_empirical"
            sample_size = len(emp_bands)
        else:
            suggested = cur_diff
            signal_source = "insufficient_data"
            sample_size = len(emp_bands)

        needs_change = signal_source != "insufficient_data" and suggested != cur_diff
        if needs_change:
            needs_change_count += 1

        items.append({
            "id": tid,
            "title": t.get("title"),
            "skill": t.get("skill"),
            "allowed_mode": t.get("allowed_mode"),
            "is_placement": bool(t.get("is_placement", False)),
            "current_difficulty": cur_diff,
            "suggested_difficulty": suggested,
            "needs_change": needs_change,
            "signal_source": signal_source,
            "avg_rasch_b": avg_b,
            "avg_attempt_band": avg_band,
            "calibrated_questions": len(cal_stats),
            "sample_size": sample_size,
        })

    items.sort(key=lambda r: (0 if r["needs_change"] else 1, -int(r["sample_size"]), str(r["skill"])))
    return {
        "summary": {
            "total_published": len(tests),
            "easy_count": counts["easy"],
            "medium_count": counts["medium"],
            "hard_count": counts["hard"],
            "needs_change_count": needs_change_count,
        },
        "items": items,
    }


def apply_difficulty_suggestions(admin_id: str, updates: List[Dict[str, str]]) -> Dict[str, Any]:
    if not updates:
        raise InvalidRequestError("Danh sách cập nhật độ khó đang trống")
    updated = 0
    for item in updates:
        tid = str(item.get("test_id") or "").strip()
        diff = str(item.get("difficulty") or "").strip().lower()
        if not tid or diff not in VALID_DIFFICULTIES:
            raise InvalidRequestError("test_id hoặc difficulty (easy|medium|hard) không hợp lệ")
        rows = db().table("tests").select("id, difficulty").eq("id", tid).limit(1).execute().data or []
        if not rows:
            continue
        before = rows[0].get("difficulty")
        res = db().table("tests").update({"difficulty": diff}).eq("id", tid).execute().data or []
        if res:
            updated += 1
            write_audit(
                admin_id,
                "calibrate_test_difficulty",
                "tests",
                tid,
                before={"difficulty": before},
                after={"difficulty": diff},
            )
    if updated > 0:
        clear_all_profile_cache()
    return {"updated_count": updated}
