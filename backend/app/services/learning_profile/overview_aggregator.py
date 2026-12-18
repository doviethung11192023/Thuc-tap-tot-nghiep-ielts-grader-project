from datetime import datetime, timedelta, timezone
from typing import Dict, Any, List
from .common import (
    TZ_VN,
    get_all_published_tests,
    get_user_answers_cached,
    get_user_attempts,
    get_learner_goal,
    get_vietnamese_month_abbr,
    compute_daily_active_minutes,
    get_from_cache,
    set_to_cache,
    round_to_ielts_band,
    to_vn_date_str,
)
from .baseline_service import (
    compute_placement_eligibility,
    is_verified_baseline,
    resolve_effective_baseline,
)
from .roadmap_aggregator import compute_personalized_roadmap
from .monthly_aggregator import compute_monthly_progression
from .adaptive_streak_service import compute_adaptive_streak
from .learner_badges_service import compute_learner_badges
from .equipped_badge_service import resolve_equipped_badge
from .gamification_state_store import get_gamification_state, sync_new_badge_notifications
from .question_type_aggregator import compute_question_type_accuracy
from .valid_study_day import (
    enrich_attempts_with_quality,
    is_valid_scored_band_attempt,
    is_valid_study_attempt,
    load_attempt_quality_map,
)
from app.services.learner_journey.next_step_builder import compute_current_bands
from app.services.recommendation_tracking import (
    apply_roadmap_experiment,
    attach_roadmap_links,
    log_impression,
)

SKILLS = ("listening", "reading", "writing", "speaking")


def _compute_unified_confidence_label(cb: Dict[str, Any]) -> str:
    mock_cnt = sum(1 for s in SKILLS if cb.get(s, {}).get("source") == "mock" and cb.get(s, {}).get("band") is not None)
    measured_cnt = sum(1 for s in SKILLS if cb.get(s, {}).get("band") is not None)
    if mock_cnt >= 2:
        return "Chuẩn Thi Thử (Mock)"
    if measured_cnt == 4:
        return "Ước lượng Luyện tập"
    if measured_cnt > 0:
        return f"Đang chẩn đoán ({measured_cnt}/4 kỹ năng)"
    return "Chưa đủ dữ liệu"


def compute_learning_profile_overview(user_id: str) -> Dict[str, Any]:
    """Tổng hợp dữ liệu thực tế cho Tab Tổng quan (Overview) chuẩn IELTS (BR-12, BR-17, Monthly)."""
    cache_key = f"overview_v3_{user_id}"
    cached = get_from_cache(cache_key)
    if cached is not None:
        return cached

    attempts = get_user_attempts(user_id)
    goal = get_learner_goal(user_id)
    quality_map = load_attempt_quality_map(user_id, attempts)
    enriched_attempts = enrich_attempts_with_quality(attempts, quality_map)
    daily_minutes = compute_daily_active_minutes(attempts, quality_map=quality_map)

    # Band hiện tại theo BR-12 (spec 005): truyền đúng 2 tham số, không dùng band tự nhập
    journey = compute_current_bands(user_id, enriched_attempts)
    cb = journey["current_bands"]
    l_score, r_score, w_score, s_score = (cb[s]["band"] or 0.0 for s in SKILLS)
    predicted_band = cb["overall"]

    had_raw_source = "baseline_source" in goal
    goal = resolve_effective_baseline(user_id, goal, enriched_attempts, cb, quality_map)
    can_retake_placement = bool(goal.get("placement_enabled", True))
    if had_raw_source:
        can_retake_placement, _, _ = compute_placement_eligibility(user_id, goal)

    roadmap_bundle = compute_personalized_roadmap(user_id, enriched_attempts, goal, current_bands=cb, quality_map=quality_map)
    roadmap_bundle, rm_exp_key, rm_arm = apply_roadmap_experiment(
        user_id, roadmap_bundle, enriched_attempts, get_all_published_tests
    )
    attach_roadmap_links(
        roadmap_bundle,
        log_impression(user_id, "roadmap", roadmap_bundle, experiment_key=rm_exp_key, arm=rm_arm),
    )
    monthly_bundle = compute_monthly_progression(user_id, enriched_attempts, daily_minutes, goal, quality_map=quality_map)
    sk_diag = roadmap_bundle["skill_diagnostics"]

    # Một tập bài hợp lệ duy nhất cho KPI, QuickStatCards, Radar counts & Donut (tổng Donut == Bài đã làm)
    valid_scored_attempts = [a for a in enriched_attempts if is_valid_scored_band_attempt(a, quality_map)]
    bands_by_skill: Dict[str, List[float]] = {s: [] for s in SKILLS}
    counts_by_skill = {s: 0 for s in SKILLS}
    total_minutes = sum(daily_minutes.values())
    for a in valid_scored_attempts:
        sk = str(a.get("skill", "")).lower()
        if sk in counts_by_skill:
            counts_by_skill[sk] += 1
            bands_by_skill[sk].append(float(a["band"]))

    all_bands = [float(a["band"]) for a in valid_scored_attempts if float(a["band"]) > 0]
    avg_band = round_to_ielts_band(sum(all_bands) / len(all_bands)) if all_bands else 0.0
    best_band = round_to_ielts_band(max(all_bands)) if all_bands else 0.0

    overall_conf = _compute_unified_confidence_label(cb)
    waiting_expert_total = sum(d["waiting_expert_count"] for d in sk_diag.values())

    prog_pct = 0
    if (
        predicted_band is not None
        and is_verified_baseline(goal.get("baseline_source"))
        and goal.get("input_band") is not None
        and goal["target_overall"] > float(goal["input_band"])
    ):
        inp_val = float(goal["input_band"])
        prog_pct = min(100, max(0, round(((predicted_band - inp_val) / (goal["target_overall"] - inp_val)) * 100)))

    all_dates = [
        d for d in (
            to_vn_date_str(a.get("submitted_at") or a.get("started_at"))
            for a in enriched_attempts
            if is_valid_study_attempt(a, quality_map)
        )
        if d
    ]
    all_dates.sort(reverse=True)

    recent_submissions = []
    for a in attempts[:5]:
        b_val = round_to_ielts_band(float(a["band"])) if a.get("band") is not None else (
            round_to_ielts_band(float(a["preliminary_band"])) if a.get("preliminary_band") is not None else None
        )
        sk = str(a.get("skill", "")).lower()
        st = a.get("status") or "in_progress"
        t_id = a.get("test_id") or ""
        if st in ("scored", "waiting_expert") and t_id:
            t_link = f"/test-practice/{sk}/{t_id}/summary?attemptId={a['id']}&returnUrl=%2Flearning-profile"
        elif st == "in_progress" and t_id:
            t_link = f"/test-practice/{sk}/{t_id}?mode={a.get('mode') or 'practice'}"
        else:
            t_link = "/test-practice/history"
        recent_submissions.append({
            "id": a["id"], "type": "test",
            "title": (a.get("tests") or {}).get("title") or f"IELTS {sk.capitalize()} Practice",
            "skill": sk,
            "mode": a.get("mode") or "practice",
            "raw_score": a.get("raw_score"),
            "total_questions": a.get("question_count"),
            "date": str(a.get("submitted_at") or a.get("started_at", ""))[:10],
            "status": st, "band": b_val, "link": t_link,
        })

    radar_data = [
        {"skill": "Writing", "score": w_score, "count": len(bands_by_skill["writing"])},
        {"skill": "Overview", "score": predicted_band or 0.0, "count": len(valid_scored_attempts)},
        {"skill": "Listening", "score": l_score, "count": len(bands_by_skill["listening"])},
        {"skill": "Reading", "score": r_score, "count": len(bands_by_skill["reading"])},
        {"skill": "Speaking", "score": s_score, "count": len(bands_by_skill["speaking"])},
    ]
    donut_data = [
        {"name": "Listening", "value": counts_by_skill["listening"], "color": "#f59e0b"},
        {"name": "Reading", "value": counts_by_skill["reading"], "color": "#10b981"},
        {"name": "Writing", "value": counts_by_skill["writing"], "color": "#2563eb"},
        {"name": "Speaking", "value": counts_by_skill["speaking"], "color": "#ef4444"},
    ]

    gstate = get_gamification_state(user_id)
    adaptive_streak = compute_adaptive_streak(enriched_attempts, daily_minutes, goal, state=gstate, quality_map=quality_map)
    frozen_set = set(adaptive_streak.get("frozen_dates") or [])

    today = datetime.now(TZ_VN).date()
    start_monday = today - timedelta(days=today.weekday()) - timedelta(weeks=12)
    weeks_data = []
    day_labels = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
    for w_idx in range(13):
        w_monday = start_monday + timedelta(weeks=w_idx)
        w_days, w_total = [], 0
        for d_offset in range(7):
            cur_date = w_monday + timedelta(days=d_offset)
            cur_str = cur_date.isoformat()
            mins = daily_minutes.get(cur_str, 0)
            w_total += mins
            w_days.append({
                "day_of_week": day_labels[d_offset],
                "date": cur_str,
                "minutes": mins,
                "is_future": cur_date > today,
                "is_frozen": cur_str in frozen_set,
            })
        weeks_data.append({"week_index": w_idx, "month_label": get_vietnamese_month_abbr(w_monday) if w_monday.day <= 7 or w_idx == 0 else "", "days": w_days, "total_minutes": w_total})

    qt_report = compute_question_type_accuracy(user_id, valid_scored_attempts, quality_map=quality_map).get("report") if valid_scored_attempts else []
    scored_ids = [a["id"] for a in valid_scored_attempts if a.get("id")][:50]
    badge_answers = get_user_answers_cached(user_id, scored_ids) if scored_ids else []
    badges = compute_learner_badges(
        enriched_attempts,
        adaptive_streak,
        goal,
        predicted_band if predicted_band is not None else roadmap_bundle["predicted_overall"],
        qt_report,
        answers=badge_answers,
        quality_map=quality_map,
    )
    sync_new_badge_notifications(user_id, badges, gstate)
    badges["equipped_badge_id"] = gstate.get("equipped_badge_id")
    badges["equipped_badge"] = resolve_equipped_badge(badges, gstate.get("equipped_badge_id"))

    result = {
        "kpis": {
            "total_time_hours": round(total_minutes / 60, 1), "total_time_minutes": total_minutes,
            "total_cups": sum(1 for b in all_bands if b >= 7.0), "total_tests_taken": len(valid_scored_attempts),
            "total_exercises_studied": len(valid_scored_attempts),
        },
        "dashboard_stats": {
            "total_submissions": len(valid_scored_attempts), "avg_band": avg_band,
            "best_band": best_band, "last_activity_date": all_dates[0] if all_dates else "-",
        },
        "recent_submissions": recent_submissions,
        "goals": {
            "input_band": goal.get("input_band"), "predicted_band": predicted_band,
            "baseline_source": goal.get("baseline_source", "unmeasured"),
            "baseline_verified_at": goal.get("baseline_verified_at"),
            "baseline_listening": goal.get("baseline_listening"),
            "baseline_reading": goal.get("baseline_reading"),
            "baseline_writing": goal.get("baseline_writing"),
            "baseline_speaking": goal.get("baseline_speaking"),
            "baseline_needs_calibration": bool(goal.get("baseline_needs_calibration", True)),
            "placement_enabled": bool(goal.get("placement_enabled", True)),
            "can_retake_placement": can_retake_placement,
            "target_band": goal["target_overall"],
            "target_listening": goal.get("target_listening", goal["target_overall"]),
            "target_reading": goal.get("target_reading", goal["target_overall"]),
            "target_writing": goal.get("target_writing", goal["target_overall"]),
            "target_speaking": goal.get("target_speaking", goal["target_overall"]),
            "confidence_label": overall_conf, "waiting_expert_count": waiting_expert_total,
            "progress_percent": prog_pct, "test_date": journey["exam"]["test_date"],
            "goal_set": journey["goal_set"],
        },
        "current_bands": cb, "exam": journey["exam"],
        "study_milestones": roadmap_bundle["study_milestones"],
        "skill_diagnostics": sk_diag,
        "roadmap": roadmap_bundle["roadmap"],
        "monthly_progression": monthly_bundle["monthly_progression"],
        "monthly_scorecard": monthly_bundle["monthly_scorecard"],
        "radar_data": radar_data, "donut_data": donut_data, "heatmap_weeks": weeks_data,
        "adaptive_streak": adaptive_streak, "badges": badges,
    }
    set_to_cache(cache_key, result, ttl_seconds=180)
    return result
