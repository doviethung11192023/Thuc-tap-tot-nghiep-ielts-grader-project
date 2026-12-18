"""Chọn danh sách đối chứng ngẫu nhiên đều (MRT Control) cùng kỹ năng và bộ lọc 14 ngày."""
import hashlib
import random
from datetime import timedelta
from typing import Any

from app.services.learner_journey.journey_constants import LR_SKILLS, MAX_SUGGESTIONS, RECENT_DAYS
from app.services.learner_journey.suggestion_picker import last_done_by_test, parse_ts, practice_tests


def _build_lr_part_candidates(skill: str, catalog: list[dict[str, Any]], attempts: list[dict[str, Any]]) -> list[dict[str, Any]]:
    if skill not in LR_SKILLS:
        return []
    last_done = last_done_by_test(attempts)
    tests = practice_tests(catalog, skill)
    out: list[dict[str, Any]] = []
    for t in tests:
        done = last_done.get(t["id"])
        done_iso = done.isoformat() if done else None
        for sec in t.get("sections") or []:
            if not sec.get("questions"):
                continue
            out.append(
                {
                    "kind": "part",
                    "skill": t["skill"],
                    "test_id": t["id"],
                    "test_title": t.get("title"),
                    "mode": "practice",
                    "parts": [sec["order_no"]],
                    "question_type": None,
                    "predicted_correct": None,
                    "last_done_at": done_iso,
                }
            )
    return out


def pick_mrt_control_suggestions(skill: str, data: Any, seed_key: str) -> list[dict[str, Any]]:
    """Chọn tối đa 3 phần đề hợp lệ theo lọc 14 ngày và xáo ngẫu nhiên đều tái lập được."""
    candidates = _build_lr_part_candidates(skill, data.catalog, data.attempts)
    if not candidates:
        return []

    cutoff = data.now - timedelta(days=RECENT_DAYS)
    fresh: list[dict[str, Any]] = []
    stale: list[dict[str, Any]] = []
    for cand in candidates:
        ts = parse_ts(cand["last_done_at"]) if cand["last_done_at"] else None
        if ts is None or ts < cutoff:
            fresh.append(cand)
        else:
            stale.append(cand)

    # Sắp thứ tự chuẩn trước khi shuffle để kết quả không phụ thuộc thứ tự mảng trả về từ DB cache.
    fresh.sort(key=lambda c: (str(c["test_id"]), tuple(c["parts"])))
    rng = random.Random(hashlib.sha256(seed_key.encode("utf-8")).digest())
    rng.shuffle(fresh)

    stale.sort(key=lambda c: (str(c["last_done_at"]), str(c["test_id"]), tuple(c["parts"])))
    return (fresh + stale)[:MAX_SUGGESTIONS]
