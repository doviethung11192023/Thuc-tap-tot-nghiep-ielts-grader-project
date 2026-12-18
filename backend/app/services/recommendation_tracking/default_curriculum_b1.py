"""Giáo trình tuyến tính chung B1 dùng làm nhánh đối chứng trong thực nghiệm RCT."""
from typing import Any

from app.services.learner_journey.journey_constants import PRACTICE_MODES, SKILLS
from app.services.learner_journey.suggestion_picker import last_done_by_test

B1_NEUTRAL_REASON = "Bài tiếp theo trong giáo trình chung"


def select_b1_tests(
    catalog: list[dict[str, Any]],
    attempts: list[dict[str, Any]],
    limit: int = 3,
) -> list[dict[str, Any]]:
    """Lấy tối đa `limit` đề practice chưa làm theo thứ tự xen kẽ L -> R -> W -> S."""
    by_skill: dict[str, list[dict[str, Any]]] = {
        sk: sorted(
            [
                t
                for t in catalog
                if str(t.get("skill") or "").lower() == sk
                and (t.get("allowed_mode") or "both") in PRACTICE_MODES
            ],
            key=lambda t: (str(t.get("created_at") or ""), str(t["id"])),
        )
        for sk in SKILLS
    }
    curriculum: list[dict[str, Any]] = []
    max_len = max((len(v) for v in by_skill.values()), default=0)
    for round_idx in range(max_len):
        for sk in SKILLS:
            if round_idx < len(by_skill[sk]):
                curriculum.append(by_skill[sk][round_idx])

    done_ids = set(last_done_by_test(attempts).keys())
    return [t for t in curriculum if t["id"] not in done_ids][:limit]


def build_b1_next_step_suggestions(tests: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Chuyển danh sách đề B1 sang shape suggestion chuẩn của thẻ Bước tiếp theo."""
    return [
        {
            "kind": "practice",
            "skill": t["skill"],
            "test_id": t["id"],
            "test_title": t.get("title"),
            "mode": "practice",
            "parts": [],
            "question_type": None,
            "predicted_correct": None,
            "last_done_at": None,
        }
        for t in tests
    ]


def build_b1_roadmap_tests(tests: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Chuyển danh sách đề B1 sang shape recommended_tests chuẩn của Lộ trình cá nhân."""
    out: list[dict[str, Any]] = []
    for idx, t in enumerate(tests, start=1):
        sk = str(t["skill"]).lower()
        default_dur = 30 if sk == "listening" else (15 if sk == "speaking" else 60)
        duration = t.get("duration_min") or t.get("duration_minutes") or default_dur
        out.append(
            {
                "id": t["id"],
                "title": t.get("title") or f"IELTS {sk.capitalize()}",
                "skill": sk,
                "duration_min": duration,
                "difficulty": t.get("difficulty") or "medium",
                "is_micro": str(t.get("source_name") or "").lower() == "micro_exercise",
                "recommended_mode": "practice",
                "action_type": "link",
                "slot_label": f"Giáo trình chung • Bước {idx}",
                "match_score": 0,
                "reason": B1_NEUTRAL_REASON,
                "link": f"/test-practice/{sk}/{t['id']}?mode=practice",
            }
        )
    return out
