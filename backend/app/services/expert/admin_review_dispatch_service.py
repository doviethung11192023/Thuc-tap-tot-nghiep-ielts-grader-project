"""Dịch vụ Admin theo dõi và điều phối (gán / chuyển giao) bài chấm Chuyên gia."""
import logging
from datetime import datetime
from typing import Any, Dict, List, Optional

from app.core.domain_errors import DomainError
from app.db.supabase import db
from app.services.admin.staff_accounts import write_audit
from app.services.expert.sla_service import TZ_VN, calculate_review_due_at, get_sla_hours
from app.services.notifications.notification_service import notify_expert_assigned

logger = logging.getLogger(__name__)


def _build_experts_workload() -> List[Dict[str, Any]]:
    """Lấy toàn bộ Expert cùng trạng thái sẵn sàng và số bài đang mở."""
    exp_rows = db().table("expert_profiles").select("user_id, is_available, max_active_reviews").execute().data or []
    if not exp_rows:
        return []

    user_ids = [r["user_id"] for r in exp_rows]
    prof_rows = (
        db().table("profiles")
        .select("id, email, full_name, is_active")
        .in_("id", user_ids)
        .execute()
        .data
        or []
    )
    prof_map = {p["id"]: p for p in prof_rows}

    open_rows = (
        db().table("review_assignments")
        .select("expert_id")
        .is_("ended_at", "null")
        .execute()
        .data
        or []
    )
    active_counts: Dict[str, int] = {}
    for row in open_rows:
        eid = row.get("expert_id")
        if eid:
            active_counts[eid] = active_counts.get(eid, 0) + 1

    experts: List[Dict[str, Any]] = []
    for exp in exp_rows:
        uid = exp["user_id"]
        prof = prof_map.get(uid, {})
        experts.append({
            "user_id": uid,
            "email": prof.get("email", ""),
            "full_name": prof.get("full_name") or prof.get("email") or "Expert",
            "is_active": bool(prof.get("is_active", True)),
            "is_available": bool(exp.get("is_available", False)),
            "max_active_reviews": int(exp.get("max_active_reviews") or 5),
            "active_open": active_counts.get(uid, 0),
        })

    experts.sort(key=lambda e: (not e["is_active"], not e["is_available"], e["active_open"], e["email"]))
    return experts


def list_admin_reviews(
    page: int = 1,
    limit: int = 20,
    status_filter: Optional[str] = None,
    skill: Optional[str] = None,
    expert_id: Optional[str] = None,
    search: Optional[str] = None,
) -> Dict[str, Any]:
    """Liệt kê tất cả review_requests kèm Expert đang giữ và danh sách tải Expert."""
    experts = _build_experts_workload()
    expert_map = {e["user_id"]: e for e in experts}

    all_reqs = (
        db().table("review_requests")
        .select("id, attempt_id, learner_id, status, requested_at")
        .order("requested_at", desc=True)
        .execute()
        .data
        or []
    )

    req_ids = [r["id"] for r in all_reqs]
    attempt_ids = list({r["attempt_id"] for r in all_reqs if r.get("attempt_id")})
    learner_ids = list({r["learner_id"] for r in all_reqs if r.get("learner_id")})

    attempts_map: Dict[str, Dict[str, Any]] = {}
    tests_map: Dict[str, str] = {}
    if attempt_ids:
        att_rows = (
            db().table("attempts")
            .select("id, skill, mode, status, test_id")
            .in_("id", attempt_ids)
            .execute()
            .data
            or []
        )
        attempts_map = {a["id"]: a for a in att_rows}
        test_ids = list({a["test_id"] for a in att_rows if a.get("test_id")})
        if test_ids:
            test_rows = db().table("tests").select("id, title").in_("id", test_ids).execute().data or []
            tests_map = {t["id"]: t.get("title") or "IELTS Test" for t in test_rows}

    learners_map: Dict[str, Dict[str, Any]] = {}
    if learner_ids:
        l_rows = db().table("profiles").select("id, email, full_name").in_("id", learner_ids).execute().data or []
        learners_map = {l["id"]: l for l in l_rows}

    asgn_by_req: Dict[str, List[Dict[str, Any]]] = {}
    if req_ids:
        asgn_rows = (
            db().table("review_assignments")
            .select("id, request_id, expert_id, assigned_at, due_at, started_at, ended_at, end_reason, note")
            .in_("request_id", req_ids)
            .order("assigned_at", desc=True)
            .execute()
            .data
            or []
        )
        for row in asgn_rows:
            asgn_by_req.setdefault(row["request_id"], []).append(row)

    summary = {
        "total": len(all_reqs),
        "waiting": sum(1 for r in all_reqs if r.get("status") == "waiting"),
        "assigned": sum(1 for r in all_reqs if r.get("status") in ("assigned", "in_progress")),
        "completed": sum(1 for r in all_reqs if r.get("status") == "completed"),
        "available_experts": sum(1 for e in experts if e["is_active"] and e["is_available"]),
    }

    enriched: List[Dict[str, Any]] = []
    q_text = (search or "").strip().lower()

    for req in all_reqs:
        att = attempts_map.get(req.get("attempt_id") or "", {})
        req_skill = att.get("skill") or "writing"
        learner = learners_map.get(req.get("learner_id") or "", {})
        test_title = tests_map.get(att.get("test_id") or "", "Đề luyện tập IELTS")
        asgns = asgn_by_req.get(req["id"], [])
        open_asgn = next((a for a in asgns if a.get("ended_at") is None), None)
        latest_asgn = open_asgn or (asgns[0] if asgns else None)

        cur_expert_id = open_asgn["expert_id"] if open_asgn else (latest_asgn["expert_id"] if latest_asgn and req.get("status") == "completed" else None)
        cur_expert = expert_map.get(cur_expert_id) if cur_expert_id else None

        if status_filter and req.get("status") != status_filter:
            continue
        if skill and req_skill != skill:
            continue
        if expert_id and cur_expert_id != expert_id:
            continue
        if q_text:
            haystack = " ".join([
                req["id"],
                req.get("attempt_id") or "",
                learner.get("email") or "",
                learner.get("full_name") or "",
                test_title,
                (cur_expert or {}).get("email") or "",
            ]).lower()
            if q_text not in haystack:
                continue

        enriched.append({
            "request_id": req["id"],
            "attempt_id": req.get("attempt_id"),
            "status": req.get("status"),
            "source": att.get("mode") or "practice",
            "skill": req_skill,
            "requested_at": req.get("requested_at"),
            "test_title": test_title,
            "learner": {
                "id": req.get("learner_id"),
                "email": learner.get("email") or "",
                "full_name": learner.get("full_name") or learner.get("email") or "Học viên",
            },
            "current_assignment": {
                "id": (open_asgn or latest_asgn)["id"],
                "expert_id": cur_expert_id,
                "expert_email": (cur_expert or {}).get("email", ""),
                "expert_name": (cur_expert or {}).get("full_name", "Expert"),
                "assigned_at": (open_asgn or latest_asgn).get("assigned_at"),
                "due_at": (open_asgn or latest_asgn).get("due_at"),
                "started_at": (open_asgn or latest_asgn).get("started_at"),
                "ended_at": (open_asgn or latest_asgn).get("ended_at"),
                "end_reason": (open_asgn or latest_asgn).get("end_reason"),
            } if (open_asgn or latest_asgn) and cur_expert_id else None,
            "reassigned_count": sum(1 for a in asgns if a.get("end_reason") == "reassigned"),
        })

    total = len(enriched)
    start = (page - 1) * limit
    paged = enriched[start : start + limit]

    return {
        "items": paged,
        "total": total,
        "page": page,
        "limit": limit,
        "summary": summary,
        "experts": experts,
    }


def _try_assign_via_rpc(
    *,
    request_id: str,
    target_expert_id: str,
    admin_user_id: str,
    due_at_iso: str,
    note: Optional[str],
) -> Optional[Dict[str, Any]]:
    """Thực thi gán/chuyển giao nguyên tử qua PostgreSQL RPC; trả None nếu môi trường chưa cài RPC."""
    client = db()
    if not hasattr(client, "rpc"):
        return None
    try:
        res = client.rpc(
            "admin_assign_review_atomic",
            {
                "p_request_id": request_id,
                "p_target_expert_id": target_expert_id,
                "p_admin_user_id": admin_user_id,
                "p_due_at": due_at_iso,
                "p_note": note,
            },
        ).execute()
    except DomainError:
        raise
    except (AttributeError, NotImplementedError) as exc:
        logger.warning("admin_assign_review_atomic unavailable on client (%s); using safe fallback", exc)
        return None
    except Exception as exc:
        msg = str(exc)
        if "ALREADY_ASSIGNED_TO_EXPERT" in msg:
            raise DomainError("Bài chấm này hiện đang được giao cho chuyên gia này rồi", 400) from exc
        if "REVIEW_REQUEST_CLOSED" in msg:
            raise DomainError("Không thể chuyển giao yêu cầu đã hoàn thành hoặc đã hủy", 400) from exc
        if "REVIEW_REQUEST_NOT_FOUND" in msg:
            raise DomainError("Yêu cầu chấm bài không tồn tại", 404) from exc
        if "EXPERT_NOT_FOUND" in msg:
            raise DomainError("Chuyên gia đích không tồn tại", 404) from exc
        if "EXPERT_INACTIVE" in msg:
            raise DomainError("Tài khoản chuyên gia đích đang bị khóa", 400) from exc
        if any(tok in msg for tok in ("PGRST202", "Could not find the function", "42883", "does not exist")):
            logger.warning("admin_assign_review_atomic RPC missing (%s); using safe 409 fallback", msg)
            return None
        raise

    data = res.data
    if isinstance(data, list):
        data = data[0] if data else None
    if isinstance(data, dict) and data.get("assignment_id"):
        return data
    return None


def _assign_with_safe_fallback(
    *,
    request_id: str,
    attempt_id: str,
    target_expert_id: str,
    admin_user_id: str,
    max_active_reviews: Any,
    now_iso: str,
    due_at_iso: str,
    note: Optional[str],
) -> Dict[str, Any]:
    """Đường dự phòng khi chưa có RPC: kiểm tra trần tải TRƯỚC khi đóng assignment cũ để tránh mồ côi bài."""
    open_res = (
        db().table("review_assignments")
        .select("id, expert_id")
        .eq("request_id", request_id)
        .is_("ended_at", "null")
        .execute()
    )
    open_asgns = open_res.data or []
    previous_expert_id: Optional[str] = None

    if open_asgns:
        if any(a.get("expert_id") == target_expert_id for a in open_asgns):
            raise DomainError("Bài chấm này hiện đang được giao cho chuyên gia này rồi", 400)
        previous_expert_id = open_asgns[0].get("expert_id")

    if max_active_reviews is not None:
        target_open = (
            db().table("review_assignments")
            .select("id")
            .eq("expert_id", target_expert_id)
            .is_("ended_at", "null")
            .execute()
            .data
            or []
        )
        if len(target_open) >= int(max_active_reviews):
            raise DomainError(
                f"Chuyên gia đã đạt giới hạn tải ({len(target_open)}/{max_active_reviews}). Vui lòng áp dụng SQL migration Admin Override hoặc chọn chuyên gia khác.",
                409,
            )

    if open_asgns:
        close_note = (note or "").strip() or f"Admin điều phối lại ({admin_user_id[:8]})"
        for a in open_asgns:
            db().table("review_assignments").update({
                "ended_at": now_iso,
                "end_reason": "reassigned",
                "reassigned_by": admin_user_id,
                "admin_role": "admin",
                "note": close_note,
            }).eq("id", a["id"]).execute()

    try:
        new_asgn = db().table("review_assignments").insert({
            "request_id": request_id,
            "attempt_id": attempt_id,
            "expert_id": target_expert_id,
            "assigned_at": now_iso,
            "due_at": due_at_iso,
        }).execute()
    except Exception as exc:
        msg = str(exc)
        if "maximum load" in msg or "check_violation" in msg or "23514" in msg:
            raise DomainError(
                "Chuyên gia đã đạt giới hạn tải. Vui lòng thử lại hoặc chọn chuyên gia khác.",
                409,
            ) from exc
        raise

    db().table("review_requests").update({"status": "assigned"}).eq("id", request_id).execute()

    assignment_id = (new_asgn.data or [{}])[0].get("id")
    return {
        "assignment_id": assignment_id,
        "previous_expert_id": previous_expert_id,
        "reassigned": bool(open_asgns),
        "capacity_override": False,
    }


def admin_assign_review_request(
    request_id: str,
    target_expert_id: str,
    admin_user_id: str,
    note: Optional[str] = None,
) -> Dict[str, Any]:
    """Admin toàn quyền gán mới hoặc chuyển giao (reassign) yêu cầu chấm cho bất kỳ Expert nào đang hoạt động."""
    req_res = db().table("review_requests").select("id, attempt_id, status").eq("id", request_id).execute()
    if not req_res.data:
        raise DomainError("Yêu cầu chấm bài không tồn tại", 404)

    req = req_res.data[0]
    if req.get("status") in ("completed", "cancelled"):
        raise DomainError("Không thể chuyển giao yêu cầu đã hoàn thành hoặc đã hủy", 400)

    exp_res = db().table("expert_profiles").select("user_id, is_available, max_active_reviews").eq("user_id", target_expert_id).execute()
    if not exp_res.data:
        raise DomainError("Chuyên gia đích không tồn tại", 404)

    prof_res = db().table("profiles").select("id, email, full_name, is_active").eq("id", target_expert_id).execute()
    if not prof_res.data or not prof_res.data[0].get("is_active", True):
        raise DomainError("Tài khoản chuyên gia đích đang bị khóa", 400)

    target_prof = prof_res.data[0]
    now_vn = datetime.now(TZ_VN)
    due_hours, _ = get_sla_hours()
    due_at = calculate_review_due_at(now_vn, due_hours)

    result = _try_assign_via_rpc(
        request_id=request_id,
        target_expert_id=target_expert_id,
        admin_user_id=admin_user_id,
        due_at_iso=due_at.isoformat(),
        note=note,
    )
    if result is None:
        result = _assign_with_safe_fallback(
            request_id=request_id,
            attempt_id=req["attempt_id"],
            target_expert_id=target_expert_id,
            admin_user_id=admin_user_id,
            max_active_reviews=exp_res.data[0].get("max_active_reviews"),
            now_iso=now_vn.isoformat(),
            due_at_iso=due_at.isoformat(),
            note=note,
        )

    assignment_id = result.get("assignment_id")
    previous_expert_id = result.get("previous_expert_id")
    reassigned = bool(result.get("reassigned"))
    capacity_override = bool(result.get("capacity_override", False))

    write_audit(
        admin_user_id,
        "reassign_review" if reassigned else "assign_review",
        "review_requests",
        request_id,
        before={"expert_id": previous_expert_id} if previous_expert_id else None,
        after={
            "expert_id": target_expert_id,
            "assignment_id": assignment_id,
            "note": note,
            "capacity_override": capacity_override,
        },
    )
    notify_expert_assigned(
        assignment_id=assignment_id,
        attempt_id=req["attempt_id"],
        expert_id=target_expert_id,
        reassigned=reassigned,
    )

    return {
        "request_id": request_id,
        "attempt_id": req["attempt_id"],
        "assignment_id": assignment_id,
        "previous_expert_id": previous_expert_id,
        "expert_id": target_expert_id,
        "expert_email": target_prof.get("email"),
        "expert_name": target_prof.get("full_name"),
        "reassigned": reassigned,
        "capacity_override": capacity_override,
    }
