"""Bộ tự động khoanh vùng ngữ cảnh câu hỏi (Smart Auto-Context Resolver) cho MoonBot AI Tutor."""
import re
from typing import Any, Dict, List, Optional, Tuple

from app.services.listening_reading.lr_test_content import lr_part

_TUTOR_STOPWORDS = {
    "cách", "phần", "nhóm", "giúp", "hướng", "dẫn", "mình", "chọn", "đúng", "trả", "lời",
    "như", "nào", "nhé", "vậy", "đoạn", "trong", "này", "giải", "thích", "kiểm", "nháp",
    "nhiều", "người", "thế", "không", "được", "what", "when", "where", "which", "whom",
    "whose", "question", "questions", "answer", "answers", "help", "with", "this", "that",
    "from", "about", "there", "their", "they", "have", "been", "into", "more", "some",
}

_RANGE_RE = re.compile(
    r"(?i)(?:\b(?:câu(?:\s+hỏi)?|questions?|q\.?))\s*(\d{1,2})\s*(?:[-–—]|đến|tới|to)\s*(?:câu\s*|q\.?)?(\d{1,2})\b"
)
_LIST_RE = re.compile(
    r"(?i)(?:\b(?:câu(?:\s+hỏi)?|questions?)|(?:\bq\.?\s*(?=\d))|#)\s*(\d{1,2}(?:\s*(?:,|và|and|&|\+)\s*(?:câu\s*|q\.?)?\d{1,2})*)"
)
_LAST_N_RE = re.compile(
    r"(?i)\b(?:(\d{1,2})\s*(?:câu(?:\s+hỏi)?\s*(?:cuối(?:\s+cùng)?|sau\s+cùng|cuối\s+bài|cuoi|chuối))|last\s+(\d{1,2})\s+questions?)\b"
)
_LAST_ONE_RE = re.compile(r"(?i)\b(?:(?:câu(?:\s+hỏi)?\s*(?:cuối(?:\s+cùng)?|sau\s+cùng|cuoi))|last\s+question)\b")
_FIRST_N_RE = re.compile(
    r"(?i)\b(?:(\d{1,2})\s*(?:câu(?:\s+hỏi)?\s*(?:đầu(?:\s+tiên)?|dau))|first\s+(\d{1,2})\s+questions?)\b"
)
_FIRST_ONE_RE = re.compile(r"(?i)\b(?:(?:câu(?:\s+hỏi)?\s*(?:đầu(?:\s+tiên)?|dau))|first\s+question)\b")
_WHOLE_PART_RE = re.compile(
    r"(?i)\b(?:cả\s+(?:phần|part|bài|đoạn)|toàn\s+(?:bộ\s+)?(?:phần|bài|part|passage)|all\s+questions(?:\s+in\s+(?:part|section))?)\b"
)
_COUNT_Q_RE = re.compile(r"(?i)\b(\d{1,2})\s*câu\b")


def _extract_blank_line(template: str, num: Any) -> str:
    if not template or num is None:
        return ""
    pat = re.compile(rf"\{{\{{\s*{re.escape(str(num))}\s*\}}\}}")
    for line in template.splitlines():
        if pat.search(line):
            return line
    return ""


def _group_label(grp: Dict[str, Any]) -> str:
    nums = sorted(int(q["number"]) for q in (grp.get("questions") or []) if q.get("number") is not None)
    if not nums:
        return ""
    return f"Questions {nums[0]}-{nums[-1]}" if len(nums) > 1 else f"Question {nums[0]}"


def _extract_explicit_numbers(msg: str) -> List[int]:
    nums: List[int] = []
    seen = set()

    def _push(n: int) -> None:
        if 1 <= n <= 40 and n not in seen:
            seen.add(n)
            nums.append(n)

    for m in _RANGE_RE.finditer(msg):
        a, b = int(m.group(1)), int(m.group(2))
        if 1 <= a < b <= 40 and (b - a) <= 15:
            for k in range(a, b + 1):
                _push(k)
    for m in _LIST_RE.finditer(msg):
        for d in re.findall(r"\d{1,2}", m.group(1)):
            _push(int(d))
    return nums


def _keyword_match_question(
    msg: str,
    groups_in_sec: List[Dict[str, Any]],
) -> Optional[Tuple[int, Dict[str, Any]]]:
    raw_tokens = re.findall(r"[A-Za-zÀ-ỹ0-9'-]{4,}", msg.lower())
    tokens = [t for t in raw_tokens if t not in _TUTOR_STOPWORDS]
    if not tokens:
        return None
    bigrams = [f"{tokens[i]} {tokens[i + 1]}" for i in range(len(tokens) - 1)]
    scored: List[Tuple[int, int, int, Dict[str, Any]]] = []
    for grp in groups_in_sec:
        tpl = str(grp.get("template") or "")
        for q in (grp.get("questions") or []):
            qno = q.get("number")
            if qno is None:
                continue
            q_text = f"{q.get('prompt') or ''} {_extract_blank_line(tpl, qno)}".lower()
            if not q_text.strip():
                continue
            hit_tokens = [tok for tok in set(tokens) if re.search(rf"\b{re.escape(tok)}\b", q_text)]
            score = len(hit_tokens) + sum(2 for bg in bigrams if bg in q_text)
            if score > 0:
                max_tok_len = max(len(t) for t in hit_tokens) if hit_tokens else 0
                scored.append((score, max_tok_len, int(qno), grp))
    if not scored:
        return None
    scored.sort(key=lambda x: (x[0], x[1]), reverse=True)
    top_score, top_len, top_q, top_grp = scored[0]
    if top_score >= 2:
        return top_q, top_grp
    ties = [s for s in scored if s[0] == top_score]
    if len(ties) == 1 and top_len >= 6:
        return top_q, top_grp
    return None


def resolve_tutor_scope(
    test: Dict[str, Any],
    message: str,
    active_section_no: int,
    requested_group_id: Optional[str],
    requested_target_q: Optional[int],
    scope_mode: str = "auto",
    allowed_section_nos: Optional[List[int]] = None,
    focused_question_no: Optional[int] = None,
    unlock_answer: bool = False,
) -> Dict[str, Any]:
    """Khoanh vùng section / group / số câu mục tiêu dựa vào tin nhắn, focus và chế độ."""
    all_secs = sorted(test.get("sections") or [], key=lambda s: int(s.get("order_no") or 0))
    allowed_set = {int(n) for n in allowed_section_nos if n is not None} if allowed_section_nos else set()
    cand_secs = [s for s in all_secs if int(s.get("order_no") or 0) in allowed_set] if allowed_set else all_secs
    if not cand_secs:
        cand_secs = all_secs

    chosen_sec = next((s for s in cand_secs if int(s.get("order_no") or 0) == int(active_section_no)), cand_secs[0] if cand_secs else None)
    if not chosen_sec:
        return {"section_no": active_section_no, "group_id": str(requested_group_id or ""), "group_label": "", "full_section": False, "target_question_no": requested_target_q, "target_question_nos": [], "auto_detected": False, "reason": "empty"}

    chosen_sec_no = int(chosen_sec.get("order_no") or 1)
    sec_by_no: Dict[int, Dict[str, Any]] = {}
    groups_by_sec: Dict[int, List[Dict[str, Any]]] = {}
    q_to_entry: Dict[int, Tuple[int, Dict[str, Any], Dict[str, Any]]] = {}
    sec_q_nums: Dict[int, List[int]] = {}
    all_allowed_groups: List[Tuple[int, Dict[str, Any]]] = []

    for s in cand_secs:
        sno = int(s.get("order_no") or 1)
        sec_by_no[sno] = s
        grps = sorted(lr_part(s).get("question_groups") or [], key=lambda g: int(g.get("order_no") or 0))
        groups_by_sec[sno] = grps
        s_nums: List[int] = []
        for g in grps:
            all_allowed_groups.append((sno, g))
            for q in sorted(g.get("questions") or [], key=lambda x: int(x.get("number") or 0)):
                if q.get("number") is not None:
                    qn = int(q["number"])
                    s_nums.append(qn)
                    q_to_entry[qn] = (sno, g, q)
        sec_q_nums[sno] = sorted(s_nums)

    active_grps = groups_by_sec.get(chosen_sec_no) or []
    active_pool = sec_q_nums.get(chosen_sec_no) or []
    req_sec_no, req_grp = chosen_sec_no, (active_grps[0] if active_grps else {})
    if requested_group_id:
        match_sec_grp = next(((sno, g) for sno, g in all_allowed_groups if str(g.get("id")) == str(requested_group_id)), None)
        if match_sec_grp:
            req_sec_no, req_grp = match_sec_grp

    def _build_for_nums(nums: List[int], sec_no: int, reason: str, auto: bool) -> Dict[str, Any]:
        pool = sec_q_nums.get(sec_no) or []
        grp_ids = [str(q_to_entry[n][1]["id"]) for n in nums if n in q_to_entry]
        distinct_grps = list(dict.fromkeys(grp_ids))
        if len(distinct_grps) == 1:
            g = q_to_entry[nums[0]][1]
            return {
                "section_no": sec_no,
                "section_obj": sec_by_no[sec_no],
                "group_id": str(g["id"]),
                "group_obj": g,
                "group_label": _group_label(g),
                "full_section": False,
                "target_question_no": nums[0] if len(nums) == 1 else None,
                "target_question_nos": nums,
                "auto_detected": auto,
                "reason": reason,
            }
        first_grp = groups_by_sec[sec_no][0]
        return {
            "section_no": sec_no,
            "section_obj": sec_by_no[sec_no],
            "group_id": str(first_grp["id"]),
            "group_obj": first_grp,
            "group_label": f"Part {sec_no} · Questions {pool[0]}-{pool[-1]}" if pool else _group_label(first_grp),
            "full_section": len(groups_by_sec[sec_no]) > 1,
            "target_question_no": nums[0] if len(nums) == 1 else None,
            "target_question_nos": nums,
            "auto_detected": auto,
            "reason": reason,
        }

    if unlock_answer:
        t_list = [int(requested_target_q)] if requested_target_q is not None else []
        return {"section_no": req_sec_no, "section_obj": sec_by_no[req_sec_no], "group_id": str(req_grp.get("id") or ""), "group_obj": req_grp, "group_label": _group_label(req_grp), "full_section": False, "target_question_no": requested_target_q, "target_question_nos": t_list, "auto_detected": False, "reason": "unlock"}

    msg_clean = (message or "").strip()
    if scope_mode != "manual" or msg_clean:
        explicit = [n for n in _extract_explicit_numbers(msg_clean) if n in q_to_entry]
        if explicit:
            in_active = [n for n in explicit if q_to_entry[n][0] == chosen_sec_no]
            t_sec = chosen_sec_no if in_active else q_to_entry[explicit[0]][0]
            scoped_nums = [n for n in explicit if q_to_entry[n][0] == t_sec]
            return _build_for_nums(scoped_nums, t_sec, "explicit_q", True)

    if active_pool and scope_mode != "manual":
        m_last_n = _LAST_N_RE.search(msg_clean)
        if m_last_n:
            n = max(1, min(10, int(m_last_n.group(1) or m_last_n.group(2))))
            return _build_for_nums(active_pool[-n:], chosen_sec_no, "relative_q", True)
        if _LAST_ONE_RE.search(msg_clean):
            return _build_for_nums([active_pool[-1]], chosen_sec_no, "relative_q", True)
        m_first_n = _FIRST_N_RE.search(msg_clean)
        if m_first_n:
            n = max(1, min(10, int(m_first_n.group(1) or m_first_n.group(2))))
            return _build_for_nums(active_pool[:n], chosen_sec_no, "relative_q", True)
        if _FIRST_ONE_RE.search(msg_clean):
            return _build_for_nums([active_pool[0]], chosen_sec_no, "relative_q", True)
        if _WHOLE_PART_RE.search(msg_clean):
            return {"section_no": chosen_sec_no, "section_obj": sec_by_no[chosen_sec_no], "group_id": str(req_grp.get("id") or ""), "group_obj": req_grp, "group_label": f"Part {chosen_sec_no} · Questions {active_pool[0]}-{active_pool[-1]}", "full_section": len(active_grps) > 1, "target_question_no": None, "target_question_nos": [], "auto_detected": True, "reason": "relative_q"}
        m_cnt = _COUNT_Q_RE.search(msg_clean)
        req_nums = [int(q["number"]) for q in (req_grp.get("questions") or []) if q.get("number") is not None]
        if m_cnt and req_nums and int(m_cnt.group(1)) == len(req_nums):
            return _build_for_nums(sorted(req_nums), req_sec_no, "relative_q", True)

    if scope_mode == "manual":
        t_list = [int(requested_target_q)] if requested_target_q is not None else []
        return {"section_no": req_sec_no, "section_obj": sec_by_no[req_sec_no], "group_id": str(req_grp.get("id") or ""), "group_obj": req_grp, "group_label": _group_label(req_grp), "full_section": False, "target_question_no": requested_target_q, "target_question_nos": t_list, "auto_detected": False, "reason": "manual"}

    kw_match = _keyword_match_question(msg_clean, active_grps)
    if kw_match:
        return _build_for_nums([kw_match[0]], chosen_sec_no, "keyword_match", True)

    if focused_question_no is not None and int(focused_question_no) in q_to_entry:
        f_num = int(focused_question_no)
        return _build_for_nums([f_num], q_to_entry[f_num][0], "focused_q", True)

    lbl = f"Part {chosen_sec_no} · Questions {active_pool[0]}-{active_pool[-1]}" if active_pool else _group_label(req_grp)
    return {
        "section_no": chosen_sec_no,
        "section_obj": sec_by_no[chosen_sec_no],
        "group_id": str(active_grps[0]["id"]) if active_grps else "",
        "group_obj": active_grps[0] if active_grps else req_grp,
        "group_label": lbl if len(active_grps) > 1 else _group_label(active_grps[0]) if active_grps else lbl,
        "full_section": len(active_grps) > 1,
        "target_question_no": None,
        "target_question_nos": [],
        "auto_detected": True,
        "reason": "section_auto",
    }
