"""Tính phễu hành vi Tầng 3 cho dashboard Admin, khớp định nghĩa với evaluation/tier3_funnel_metrics.py."""
from collections import defaultdict
from datetime import timedelta
import json
from typing import Any, Optional
from zoneinfo import ZoneInfo

from .evaluation_data_readers import parse_iso_dt

VN_TZ = ZoneInfo("Asia/Ho_Chi_Minh")


def _extract_test_ids(raw_items: Any) -> set[str]:
    items = raw_items
    if isinstance(items, str):
        try:
            items = json.loads(items)
        except Exception:
            return set()
    if not isinstance(items, list):
        return set()
    return {str(it["test_id"]) for it in items if isinstance(it, dict) and it.get("test_id")}


def _rate_block(count: int, total: int) -> dict[str, Any]:
    return {"count": int(count), "total": int(total), "rate": (round(count / total, 4) if total > 0 else 0.0)}


def _compute_subset(
    impressions: list[dict[str, Any]],
    att_by_imp: dict[str, list[dict[str, Any]]],
    att_by_learner: dict[str, list[dict[str, Any]]],
) -> dict[str, Any]:
    """
    Tính start_and_keep_24h, valid_completion, follow_7d, retention_7d và phân bố rank.

    Ghi chú: vì cột rec_attributed_at chưa áp lên DB, bài practice làm tiếp có rec_impression_id
    được tính vào start_and_keep_24h nếu started_at hoặc submitted_at rơi vào [ts, ts + 24h].
    Mốc hoạt động của follow_7d và retention_7d dùng submitted_at nếu có và sau ts, ngược lại started_at.
    """
    total_imp = len(impressions)
    learners = {str(r["learner_id"]) for r in impressions if r.get("learner_id")}
    if total_imp == 0:
        empty_rate = _rate_block(0, 0)
        return {
            "impressions": 0, "learners": 0,
            "start_and_keep_24h": empty_rate, "valid_completion": empty_rate,
            "follow_7d": empty_rate, "retention_7d": empty_rate,
            "rank_distribution": {"1": 0, "2": 0, "3": 0, "other": 0},
            "daily_series": [],
        }

    starts_24h, follows_7d, retentions_7d = 0, 0, 0
    linked_all: list[dict[str, Any]] = []
    daily_counts: dict[str, dict[str, int]] = defaultdict(lambda: {"impressions": 0, "started_24h": 0})

    for imp in impressions:
        ts = parse_iso_dt(imp.get("created_at"))
        if ts is None:
            continue
        day_vn = ts.astimezone(VN_TZ).date().isoformat()
        daily_counts[day_vn]["impressions"] += 1
        t24, t7d = ts + timedelta(hours=24), ts + timedelta(days=7)

        iid = str(imp["id"])
        linked = att_by_imp.get(iid) or []
        linked_all.extend(linked)
        started = any(
            ((st := parse_iso_dt(a.get("started_at"))) is not None and ts <= st <= t24)
            or ((sub := parse_iso_dt(a.get("submitted_at"))) is not None and ts <= sub <= t24)
            for a in linked
        )
        if started:
            starts_24h += 1
            daily_counts[day_vn]["started_24h"] += 1

        disp_tids = _extract_test_ids(imp.get("items"))
        l_atts = att_by_learner.get(str(imp.get("learner_id") or "")) or []
        any_in_7d, follow_in_7d = False, False
        for att in l_atts:
            sub = parse_iso_dt(att.get("submitted_at"))
            st = parse_iso_dt(att.get("started_at"))
            act_ts = sub if (sub is not None and sub > ts) else st
            if act_ts is not None and ts < act_ts <= t7d:
                any_in_7d = True
                if str(att.get("test_id") or "") in disp_tids:
                    follow_in_7d = True
        if any_in_7d:
            retentions_7d += 1
        if follow_in_7d:
            follows_7d += 1

    scored_cnt = sum(1 for a in linked_all if a.get("status") == "scored")
    rank_dist = {"1": 0, "2": 0, "3": 0, "other": 0}
    for a in linked_all:
        rk = a.get("rec_rank")
        if rk in (1, 2, 3):
            rank_dist[str(rk)] += 1
        elif rk is not None:
            rank_dist["other"] += 1

    daily_series = [{"date": d, **daily_counts[d]} for d in sorted(daily_counts)]
    return {
        "impressions": total_imp,
        "learners": len(learners),
        "start_and_keep_24h": _rate_block(starts_24h, total_imp),
        "valid_completion": _rate_block(scored_cnt, len(linked_all)),
        "follow_7d": _rate_block(follows_7d, total_imp),
        "retention_7d": _rate_block(retentions_7d, total_imp),
        "rank_distribution": rank_dist,
        "daily_series": daily_series,
    }


def aggregate_funnel(
    impressions: list[dict[str, Any]],
    attributed_attempts: list[dict[str, Any]],
    learner_attempts: list[dict[str, Any]],
    engine_filter: str = "all",
) -> dict[str, Any]:
    """Tổng hợp phễu Tầng 3 theo bộ lọc engine ('all' | 'next_step' | 'roadmap'), không trả PII."""
    att_by_imp: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for a in attributed_attempts:
        iid = a.get("rec_impression_id")
        if iid:
            att_by_imp[str(iid)].append(a)

    att_by_learner: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for a in learner_attempts:
        lid = a.get("learner_id")
        if lid:
            att_by_learner[str(lid)].append(a)

    selected = impressions if engine_filter == "all" else [r for r in impressions if r.get("engine") == engine_filter]
    overall = _compute_subset(selected, att_by_imp, att_by_learner)
    by_engine = {
        eng: _compute_subset([r for r in impressions if r.get("engine") == eng], att_by_imp, att_by_learner)
        for eng in ("next_step", "roadmap")
    }
    return {"overall": overall, "by_engine": by_engine}
