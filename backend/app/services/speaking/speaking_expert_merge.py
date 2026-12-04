"""Hợp nhất kết quả Speaking từ AI (grading_runs.output) và override của Expert."""
import copy
import re
from typing import Any, Optional

from app.services.speaking.speaking_grading_service import CRITERION_CODES

_CODE_TO_OVERALL_KEY = {
    "FC": "fluency_coherence",
    "LR": "lexical_resource",
    "GRA": "grammatical_range_and_accuracy",
    "P": "pronunciation",
}


def _norm_q(text: str | None) -> str:
    return re.sub(r"\s+", " ", (text or "").lower()).strip()


def merge_expert_speaking_output(
    base_output: Optional[dict[str, Any]],
    evaluation: Optional[dict[str, Any]],
    criteria: Optional[list[dict[str, Any]]] = None,
) -> dict[str, Any]:
    """
    Khi bài Speaking do Expert chấm chính thức (evaluator_type == 'expert'),
    overlay detail_json, evaluation.feedback và criterion_scores lên output của AI.
    Giữ nguyên backward-compatibility khi detail_json là None.
    """
    merged = copy.deepcopy(base_output) if isinstance(base_output, dict) else {}
    if not evaluation or evaluation.get("evaluator_type") != "expert":
        return merged

    detail_json = evaluation.get("detail_json")
    detail = detail_json if isinstance(detail_json, dict) else {}
    expert_criteria = criteria or []
    crit_by_code = {str(c.get("code") or "").upper(): c for c in expert_criteria if c.get("code")}

    # 1. Sync overall (summary = Expert feedback; plans = detail_json.overall)
    overall = copy.deepcopy(merged.get("overall")) if isinstance(merged.get("overall"), dict) else {}
    overall_ov = detail.get("overall") if isinstance(detail.get("overall"), dict) else {}
    if isinstance(overall_ov.get("priority_actions"), list):
        overall["priority_actions"] = overall_ov["priority_actions"]
    if isinstance(overall_ov.get("seven_day_plan"), list):
        overall["seven_day_plan"] = overall_ov["seven_day_plan"]

    fb = str(evaluation.get("feedback") or "").strip()
    if fb:
        overall["overall_summary"] = fb

    crit_analysis = overall.get("criteria_analysis") if isinstance(overall.get("criteria_analysis"), dict) else None
    if crit_analysis and crit_by_code:
        for code, overall_key in _CODE_TO_OVERALL_KEY.items():
            cs = crit_by_code.get(code)
            if cs and cs.get("comment") and isinstance(crit_analysis.get(overall_key), dict):
                crit_analysis[overall_key]["summary"] = cs["comment"]

    if overall:
        merged["overall"] = overall

    # 2. Sync parts & per-question analysis
    parts = copy.deepcopy(merged.get("parts")) if isinstance(merged.get("parts"), dict) else {}
    parts_ov = detail.get("parts") if isinstance(detail.get("parts"), dict) else {}
    for part_key, part_val in parts_ov.items():
        if not isinstance(part_val, dict):
            continue
        cur_part = parts.get(part_key) if isinstance(parts.get(part_key), dict) else {"part": part_key, "answers": []}
        if part_val.get("part_summary") is not None:
            cur_part["part_summary"] = part_val["part_summary"]
        if isinstance(part_val.get("answers"), list):
            cur_answers = list(cur_part.get("answers") or [])
            idx_by_q = {_norm_q(a.get("question")): i for i, a in enumerate(cur_answers) if isinstance(a, dict)}
            for ov_ans in part_val["answers"]:
                if not isinstance(ov_ans, dict):
                    continue
                nq = _norm_q(ov_ans.get("question"))
                if nq and nq in idx_by_q:
                    cur_answers[idx_by_q[nq]] = {**cur_answers[idx_by_q[nq]], **ov_ans}
                else:
                    cur_answers.append(ov_ans)
            cur_part["answers"] = cur_answers
        parts[part_key] = cur_part
    if parts:
        merged["parts"] = parts

    # 3. Sync per-response edits / strengths / pronunciation_hints
    resp_ov = detail.get("responses") if isinstance(detail.get("responses"), dict) else {}
    if resp_ov:
        resps = list(merged.get("responses") or [])
        by_id = {r["response_id"]: r for r in resps if isinstance(r, dict) and r.get("response_id")}
        for rid, ov in resp_ov.items():
            if not isinstance(ov, dict):
                continue
            target = by_id.get(rid)
            if target is None:
                target = {"response_id": rid}
                resps.append(target)
                by_id[rid] = target
            for field in ("edits", "strengths", "pronunciation_hints"):
                if isinstance(ov.get(field), list):
                    target[field] = ov[field]
        merged["responses"] = resps

    # 4. Sync criteria_detail from Expert's official criterion_scores
    if crit_by_code:
        crit_map = copy.deepcopy(merged.get("criteria")) if isinstance(merged.get("criteria"), dict) else {}
        for ai_key, code in CRITERION_CODES.items():
            cs = crit_by_code.get(code)
            if not cs:
                continue
            entry = crit_map.get(ai_key) if isinstance(crit_map.get(ai_key), dict) else {}
            if cs.get("band") is not None:
                entry["band"] = float(cs["band"])
            if cs.get("comment"):
                entry["summary"] = cs["comment"]
            crit_map[ai_key] = entry
        merged["criteria"] = crit_map

    return merged
