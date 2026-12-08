"""Xây dựng ngữ cảnh đề Listening/Reading phía Server (tuân thủ Ràng buộc 8 / FR-14, cấm lộ xuống FE)."""
from typing import Any, Dict, List, Optional, Tuple

from app.core.domain_errors import ForbiddenError, NotFoundError
from app.services.learning_profile.common import get_from_cache, set_to_cache
from app.services.learning_profile.overview_aggregator import compute_learning_profile_overview
from app.services.listening_reading.lr_test_content import load_lr_question_keys, load_lr_test, lr_part
from app.services.practice.practice_attempt_lifecycle import get_owned_attempt
from app.services.tutor.reading_paragraph_indexer import format_reading_passage_for_tutor
from app.services.tutor.tutor_scope_resolver import resolve_tutor_scope


def _load_test_bundle_cached(test_id: str) -> Optional[Dict[str, Any]]:
    """Tải và cache RAM 5 phút toàn bộ đề L/R + question_keys trên server."""
    key = f"tutor_lr_bundle_{test_id}"
    cached = get_from_cache(key)
    if cached is not None:
        return cached
    test = load_lr_test(test_id)
    if not test:
        return None
    qids = [
        q["id"]
        for s in (test.get("sections") or [])
        for g in (lr_part(s).get("question_groups") or [])
        for q in (g.get("questions") or [])
    ]
    key_map = load_lr_question_keys(qids)
    bundle = {"test": test, "keys": key_map}
    set_to_cache(key, bundle, ttl_seconds=300)
    return bundle


def verify_practice_attempt(attempt_id: str, user_id: str, cfg: Dict[str, Any]) -> Dict[str, Any]:
    """Xác thực quyền sở hữu và chặn cứng chế độ Thi thử (Mock/Exam) + cấu hình Admin."""
    attempt = get_owned_attempt(attempt_id, user_id)
    if not attempt:
        raise NotFoundError("Phiên làm bài không tồn tại")
    if attempt.get("status") == "abandoned":
        raise ForbiddenError("Phiên làm bài này đã bị hủy")
    if attempt.get("skill") not in ("listening", "reading"):
        raise ForbiddenError("Trợ lý AI chỉ hỗ trợ kỹ năng Listening và Reading")
    if attempt.get("mode") != "practice":
        raise ForbiddenError("Trợ lý AI bị khóa hoàn toàn trong chế độ Phòng thi (Mock) để đảm bảo chuẩn đánh giá BR-12")
    if not cfg.get("enabled"):
        raise ForbiddenError("Trợ lý AI đang tạm tắt bởi Quản trị viên")
    if attempt["skill"] not in (cfg.get("enabled_skills") or []):
        raise ForbiddenError(f"Trợ lý AI đang tạm tắt cho kỹ năng {attempt['skill'].capitalize()}")
    return attempt


def list_public_question_groups(test_id: str) -> Tuple[str, List[Dict[str, Any]]]:
    """Trả danh sách nhóm câu hỏi an toàn cho UI chọn phạm vi (tuyệt đối KHÔNG kèm transcript/đáp án)."""
    bundle = _load_test_bundle_cached(test_id)
    if not bundle:
        return "", []
    test = bundle["test"]
    out: List[Dict[str, Any]] = []
    for sec in sorted(test.get("sections") or [], key=lambda s: s.get("order_no") or 0):
        sno = int(sec.get("order_no") or 1)
        for grp in sorted(lr_part(sec).get("question_groups") or [], key=lambda g: g.get("order_no") or 0):
            nums = sorted(int(q["number"]) for q in (grp.get("questions") or []) if q.get("number") is not None)
            if not nums:
                continue
            label = f"Questions {nums[0]}-{nums[-1]}" if len(nums) > 1 else f"Question {nums[0]}"
            out.append({
                "id": grp["id"],
                "section_no": sno,
                "label": label,
                "question_numbers": nums,
                "question_type": grp.get("question_type") or "other",
            })
    return str(test.get("title") or ""), out


def _serialize_group(chosen_grp: Dict[str, Any], key_map: Dict[str, Dict[str, Any]]) -> Dict[str, Any]:
    qs_payload: List[Dict[str, Any]] = []
    nums: List[int] = []
    group_opts = [f"{o.get('label')}. {o.get('text')}" for o in (chosen_grp.get("group_options") or [])]
    for q in sorted(chosen_grp.get("questions") or [], key=lambda x: x.get("number") or 0):
        num = int(q.get("number") or 0)
        nums.append(num)
        q_opts = [f"{o.get('label')}. {o.get('text')}" for o in (q.get("question_options") or [])]
        krow = key_map.get(q["id"]) or {}
        qs_payload.append({
            "id": q["id"],
            "number": num,
            "prompt": q.get("prompt") or "",
            "options": q_opts or group_opts,
            "accepted_answers": krow.get("accepted_answers") or [],
            "explanation": krow.get("explanation") or "",
            "evidence": krow.get("evidence") or "",
        })
    group_label = f"Questions {nums[0]}-{nums[-1]}" if len(nums) > 1 else (f"Question {nums[0]}" if nums else "")
    return {
        "group_id": str(chosen_grp["id"]),
        "group_label": group_label,
        "question_type": chosen_grp.get("question_type") or "",
        "question_subtype": chosen_grp.get("subtype") or "",
        "instructions": chosen_grp.get("instructions") or "",
        "max_words": chosen_grp.get("max_words"),
        "group_template": chosen_grp.get("template") or "",
        "group_options": group_opts,
        "has_diagram_image": bool(chosen_grp.get("image_key")),
        "select_count": chosen_grp.get("select_count"),
        "questions": qs_payload,
    }


def build_server_context_payload(
    attempt: Dict[str, Any],
    user_id: str,
    section_no: int,
    question_group_id: Optional[str],
    enable_band_adaptive: bool,
    message: str = "",
    scope_mode: str = "manual",
    allowed_section_nos: Optional[List[int]] = None,
    focused_question_no: Optional[int] = None,
    requested_target_q: Optional[int] = None,
    unlock_answer: bool = False,
) -> Dict[str, Any]:
    """Lắp ráp ngữ cảnh thông minh theo câu/nhóm hoặc cả Part (server-side only)."""
    bundle = _load_test_bundle_cached(attempt["test_id"])
    if not bundle:
        raise NotFoundError("Không tìm thấy nội dung bài thi")
    test, key_map = bundle["test"], bundle["keys"]
    scope = resolve_tutor_scope(
        test=test,
        message=message,
        active_section_no=section_no,
        requested_group_id=question_group_id,
        requested_target_q=requested_target_q,
        scope_mode=scope_mode,
        allowed_section_nos=allowed_section_nos,
        focused_question_no=focused_question_no,
        unlock_answer=unlock_answer,
    )
    chosen_sec = scope.get("section_obj")
    chosen_grp = scope.get("group_obj")
    if not chosen_sec:
        raise NotFoundError("Không tìm thấy phần thi")
    if not chosen_grp:
        raise NotFoundError("Không tìm thấy nhóm câu hỏi")

    lr = lr_part(chosen_sec)
    all_groups = sorted(lr.get("question_groups") or [], key=lambda g: g.get("order_no") or 0)
    if scope.get("full_section") and len(all_groups) > 1:
        section_groups = [_serialize_group(g, key_map) for g in all_groups]
        primary_grp = section_groups[0]
        qs_payload = [q for sg in section_groups for q in sg["questions"]]
    else:
        primary_grp = _serialize_group(chosen_grp, key_map)
        section_groups = []
        qs_payload = primary_grp["questions"]

    raw_passage = lr.get("passage") or ""
    context_text = (
        format_reading_passage_for_tutor(raw_passage)
        if attempt["skill"] == "reading"
        else (lr.get("transcript") or raw_passage)
    )
    if not context_text.strip():
        context_text = "[Nội dung văn bản/transcript của phần này chưa có trong hệ thống; hãy hướng dẫn dựa trên câu hỏi và chiến thuật IELTS.]"

    learner_band = None
    if enable_band_adaptive:
        try:
            ov = compute_learning_profile_overview(user_id)
            learner_band = (ov.get("skill_diagnostics") or {}).get(attempt["skill"], {}).get("current_band")
        except Exception:
            learner_band = None

    public_scope = {k: v for k, v in scope.items() if k not in ("section_obj", "group_obj")}
    return {
        "skill": attempt["skill"],
        "test_title": test.get("title") or "",
        "section_no": int(chosen_sec.get("order_no") or 1),
        "group_id": primary_grp["group_id"],
        "group_label": scope.get("group_label") or primary_grp["group_label"],
        "question_type": "mixed" if len(section_groups) > 1 else primary_grp["question_type"],
        "question_subtype": primary_grp["question_subtype"],
        "instructions": primary_grp["instructions"],
        "max_words": primary_grp["max_words"],
        "group_template": "" if section_groups else primary_grp["group_template"],
        "group_options": [] if section_groups else primary_grp["group_options"],
        "has_diagram_image": False if section_groups else primary_grp["has_diagram_image"],
        "select_count": None if section_groups else primary_grp["select_count"],
        "section_groups": section_groups,
        "target_question_nos": scope.get("target_question_nos") or [],
        "resolved_scope": public_scope,
        "context_text": context_text,
        "questions": qs_payload,
        "learner_band": learner_band,
    }
