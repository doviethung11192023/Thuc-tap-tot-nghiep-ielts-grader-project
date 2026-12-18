"""Tổng hợp phân bố cá nhân hoá gợi ý và lịch sử mục tiêu học viên (không PII)."""
from collections import Counter, defaultdict
import json
from typing import Any, Optional


def _parse_json_obj(val: Any) -> Any:
    if isinstance(val, str):
        try:
            return json.loads(val)
        except Exception:
            return None
    return val


def _weak_spot_label(raw: Any) -> Optional[str]:
    obj = _parse_json_obj(raw)
    if isinstance(obj, dict):
        lbl = obj.get("label") or obj.get("key")
        return str(lbl).strip() if lbl else None
    if isinstance(obj, str) and obj.strip():
        return obj.strip()
    return None


def _parse_items(raw: Any) -> list[dict[str, Any]]:
    obj = _parse_json_obj(raw)
    return [it for it in obj if isinstance(it, dict)] if isinstance(obj, list) else []


def aggregate_personalization(
    impressions: list[dict[str, Any]],
    goal_history: list[dict[str, Any]],
    current_targets: list[dict[str, Any]],
) -> dict[str, Any]:
    """Tổng hợp kỹ năng ưu tiên, top dạng yếu, độ đa dạng danh sách, goal history và dự đoán Elo."""
    skill_by_engine: dict[str, dict[str, int]] = {"next_step": defaultdict(int), "roadmap": defaultdict(int)}
    weak_counts: Counter[str] = Counter()
    unique_hashes: set[str] = set()
    unique_learners: set[str] = set()
    unique_tests: set[str] = set()
    pred_values: list[float] = []

    for imp in impressions:
        eng = str(imp.get("engine") or "")
        if imp.get("learner_id"):
            unique_learners.add(str(imp["learner_id"]))
        if imp.get("list_hash"):
            unique_hashes.add(str(imp["list_hash"]))
        ps = imp.get("priority_skill")
        if ps and eng in skill_by_engine:
            skill_by_engine[eng][str(ps)] += 1
        ws_lbl = _weak_spot_label(imp.get("weak_spot"))
        if ws_lbl:
            weak_counts[ws_lbl] += 1
        for it in _parse_items(imp.get("items")):
            if it.get("test_id"):
                unique_tests.add(str(it["test_id"]))
            if eng == "next_step":
                pv = it.get("predicted_correct")
                if pv is not None and not isinstance(pv, bool):
                    try:
                        pred_values.append(float(pv))
                    except (TypeError, ValueError):
                        pass

    n_learners = len(unique_learners)
    top_weak_spots = [{"label": lbl, "count": cnt} for lbl, cnt in weak_counts.most_common(10)]

    goal_learners = {str(r["learner_id"]) for r in goal_history if r.get("learner_id")}
    band_counts: Counter[str] = Counter()
    for row in current_targets:
        val = row.get("target_overall")
        if val is not None:
            try:
                band_counts[f"{float(val):.1f}"] += 1
            except (TypeError, ValueError):
                pass
    target_dist = [{"band": b, "count": band_counts[b]} for b in sorted(band_counts, key=float)]

    return {
        "priority_skill_by_engine": {k: dict(sorted(v.items())) for k, v in skill_by_engine.items()},
        "top_weak_spots": top_weak_spots,
        "diversity": {
            "unique_lists": len(unique_hashes),
            "unique_learners": n_learners,
            "lists_per_learner": (round(len(unique_hashes) / n_learners, 2) if n_learners > 0 else 0.0),
            "unique_tests_recommended": len(unique_tests),
        },
        "goal_history": {
            "changes_count": len(goal_history),
            "learners_changed_count": len(goal_learners),
            "current_target_distribution": target_dist,
        },
        "engine_a_avg_predicted_correct": (round(sum(pred_values) / len(pred_values), 4) if pred_values else None),
    }
