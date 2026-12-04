"""Tests cho luồng Chuyên gia chấm Speaking: sanitize pre-fill, workspace context, draft/submit task_no=0 + detail_json, và merge sang Student."""
import asyncio
from datetime import datetime, timedelta

from tests.fake_supabase import FakeSupabase
from app.api.endpoints.expert import workspace as expert_workspace_ep
from app.core.security import User
from app.services.expert import (
    ai_prefill_sanitizer,
    dispatcher,
    expert_draft_service,
    expert_policy_config,
    expert_workspace_service,
    review_completeness_validator,
    review_submit_service,
)
from app.services.speaking import speaking_expert_merge, speaking_result_views

TZ_VN = review_completeness_validator.TZ_VN


def test_sanitize_ai_technical_tokens_passes_pillar1_validator():
    raw = "The reliability of the assessment is low due to 'channels_disagree' and low word confidence score."
    cleaned = ai_prefill_sanitizer.sanitize_ai_technical_tokens(raw)
    assert "channels_disagree" not in cleaned.lower()
    assert "word confidence score" not in cleaned.lower()
    assert review_completeness_validator.find_ai_error_matches(cleaned) == []
    assert ai_prefill_sanitizer.sanitize_ai_technical_tokens("None") == ""


def test_speaking_workspace_enriches_context_and_sanitizes_dirty_draft(monkeypatch):
    fake = FakeSupabase(
        review_assignments=[{
            "id": "asg1",
            "request_id": "rq1",
            "attempt_id": "att1",
            "expert_id": "exp1",
            "assigned_at": "2026-12-03T10:00:00+07:00",
            "due_at": "2026-12-05T10:00:00+07:00",
            "evaluation_id": "ev_exp",
            "ended_at": None,
        }],
        attempts=[{
            "id": "att1",
            "learner_id": "stu1",
            "skill": "speaking",
            "mode": "practice",
            "started_at": "2026-12-03T09:00:00+07:00",
            "submitted_at": "2026-12-03T09:15:00+07:00",
            "test_id": "t1",
            "tests": {"id": "t1", "title": "Full test 22", "skill": "speaking"},
        }],
        learner_profiles=[{"user_id": "stu1", "target_overall": 7.0, "target_speaking": 6.5}],
        criteria=[
            {"id": "c_fc", "code": "FC", "name": "Fluency and Coherence", "skill": "speaking"},
            {"id": "c_p", "code": "P", "name": "Pronunciation", "skill": "speaking"},
        ],
        sections=[{"id": "sec1", "order_no": 1, "title": "Part 1"}],
        speaking_responses=[{
            "id": "resp1",
            "attempt_id": "att1",
            "speaking_question_id": "q1",
            "section_id": "sec1",
            "audio_key": None,
            "duration_ms": 29000,
            "transcript": "They is close to me.",
            "confirmed_at": "2026-12-03T09:10:00+07:00",
            "audio_deleted_at": None,
            "speaking_questions": {"order_no": 1, "prompt": "Who do you share news with?"},
        }],
        speech_metrics=[{"response_id": "resp1", "name": "words_per_minute", "value": 146.8}],
        evaluations=[
            {"id": "ev_ai", "attempt_id": "att1", "evaluator_type": "ai", "status": "done", "overall_band": 4.0, "feedback": "AI summary"},
            {
                "id": "ev_exp",
                "attempt_id": "att1",
                "evaluator_type": "expert",
                "status": "draft",
                "overall_band": 4.0,
                "feedback": "AI summary",
                "detail_json": {"change_reason": "Giữ tiêu chuẩn khảo thí thực tế"},
            },
        ],
        criterion_scores=[
            {"evaluation_id": "ev_ai", "criterion_id": "c_p", "task_no": 0, "band": 3.0, "comment": "Low due to 'channels_disagree'.", "criteria": {"code": "P", "name": "Pronunciation"}},
            {"evaluation_id": "ev_exp", "criterion_id": "c_p", "task_no": 0, "band": 3.0, "comment": "Low due to 'channels_disagree'.", "criteria": {"code": "P", "name": "Pronunciation"}},
        ],
        annotations=[],
        grading_runs=[{
            "id": "gr1",
            "evaluation_id": "ev_ai",
            "status": "done",
            "started_at": "2026-12-03T09:16:00+07:00",
            "output": {
                "speech_metrics": {"words_per_minute": 145.2},
                "pronunciation": {"band": 3.0, "reliable": False, "reliability_notes": ["channels_disagree"], "word_confidence": 0.75},
                "coverage": {"answered": 1, "total": 7, "max_band": 5.0, "note": "BR-23 note"},
                "intelligibility": {"max_band": 4.0, "note": "BR-24 note"},
                "length": {"word_count": 38, "language_max": 5.0, "note": "BR-25 note"},
                "responses": [{
                    "response_id": "resp1",
                    "edits": [{"kind": "replace", "criterion": "GRA", "category": "sva", "original": "is", "corrected": "are", "explanation": "Plural", "start": 5, "end": 7}],
                    "strengths": [],
                    "pronunciation_hints": [],
                    "metrics": {"words_per_minute": 146.8, "filler_count": 6},
                }],
                "parts": {
                    "part1": {
                        "part": "part1",
                        "part_summary": "Needs fluency",
                        "answers": [{"question": "Who do you share news with?", "relevance": "full", "development": "adequate", "upgraded_answer": "My parents."}],
                    }
                },
                "overall": {"overall_summary": "Band 4.0", "priority_actions": [], "seven_day_plan": []},
                "criteria": {"pr": {"band": 3.0, "summary": "AI detail"}},
            },
        }],
    )
    monkeypatch.setattr(expert_workspace_service, "db", lambda: fake)
    monkeypatch.setattr(expert_policy_config, "db", lambda: fake)

    user = User(id="exp1", email="exp@test.vn", role="expert")
    ws = asyncio.run(expert_workspace_ep.get_assignment_workspace("asg1", current_user=user))

    q0 = ws["content"]["questions"][0]
    assert q0["metrics"]["words_per_minute"] == 146.8
    assert len(q0["edits"]) == 1
    assert q0["analysis"]["relevance"] == "full"
    assert q0["part_summary"] == "Needs fluency"
    assert ws["speaking_ai_context"]["coverage"]["max_band"] == 5.0
    assert ws["speaking_ai_context"]["pronunciation"]["reliability_notes"] == ["channels_disagree"]
    assert "channels_disagree" not in ws["expert_draft"]["criteria"][0]["comment"].lower()
    assert ws["expert_draft"]["change_reason"] == "Giữ tiêu chuẩn khảo thí thực tế"


def test_draft_and_submit_speaking_normalizes_task_no_zero_and_persists_detail_json(monkeypatch):
    now = datetime.now(TZ_VN)
    fake = FakeSupabase(
        expert_profiles=[{"user_id": "exp1", "is_available": True, "tier": "standard", "consecutive_clean_reviews": 0}],
        review_requests=[{"id": "rq1", "attempt_id": "att1", "status": "assigned"}],
        review_assignments=[{
            "id": "asg1", "request_id": "rq1", "attempt_id": "att1", "expert_id": "exp1",
            "assigned_at": (now - timedelta(hours=2)).isoformat(),
            "started_at": (now - timedelta(minutes=10)).isoformat(),
            "due_at": (now + timedelta(hours=20)).isoformat(),
            "ended_at": None, "evaluation_id": "ev_exp",
        }],
        attempts=[{"id": "att1", "skill": "speaking", "learner_id": "stu1"}],
        evaluations=[
            {"id": "ev_ai", "attempt_id": "att1", "evaluator_type": "ai", "status": "done", "overall_band": 4.0, "feedback": "Your overall IELTS Speaking band is 4.0."},
            {"id": "ev_exp", "attempt_id": "att1", "evaluator_type": "expert", "status": "draft", "overall_band": 4.0, "feedback": ""},
        ],
        criterion_scores=[],
        annotations=[],
    )
    for mod in (expert_draft_service, dispatcher, review_submit_service, expert_policy_config):
        if hasattr(mod, "db"):
            monkeypatch.setattr(mod, "db", lambda: fake)
    monkeypatch.setattr("app.services.notifications.notification_service.db", lambda: fake)
    monkeypatch.setattr(review_submit_service, "schedule_expert_gap_scores", lambda _aid: None)
    monkeypatch.setattr(review_submit_service, "refresh_single_expert_tier", lambda _eid, _now: None)
    monkeypatch.setattr(review_submit_service, "invalidate_user_profile_cache", lambda _uid: None)

    crit_payload = [
        {"criterion_id": f"c{i}", "task_no": 1, "skill": "speaking", "band": 6.0, "comment": "Thí sinh trả lời tự tin, phát âm khá rõ ràng và có cấu trúc câu mạch lạc."}
        for i in range(4)
    ]
    detail_payload = {
        "parts": {"part1": {"part_summary": "Chuyên gia nhận xét Part 1 ổn định.", "answers": [{"question": "Q1", "relevance": "full", "upgraded_answer": "Upgraded by Expert"}]}},
        "overall": {"priority_actions": [{"focus": "Luyện âm cuối", "why": "Giúp tăng độ rõ", "practice_activity": "Đọc chậm"}], "seven_day_plan": [{"day": 1, "task": "Shadowing"}]},
    }
    ann_payload = [{
        "type": "error", "category": "P", "original_text": "they is", "corrected_text": "they are",
        "explanation": "Lỗi hòa hợp chủ vị khi nói", "response_id": "resp1", "start_ms": 12000, "end_ms": 13000, "start_pos": 5, "end_pos": 12,
    }]

    asyncio.run(expert_draft_service.save_expert_grading_draft("asg1", "exp1", {
        "overall_band": 6.0, "criterion_scores": crit_payload, "annotations": ann_payload,
        "feedback": "Thí sinh đạt Band 6.0 nhờ giao tiếp tự nhiên và phát âm ổn.",
        "change_reason": "Âm thanh thu kém làm AI chấm thấp hơn năng lực thật.",
        "detail_json": detail_payload,
    }))
    assert all(row["task_no"] == 0 for row in fake.tables["criterion_scores"])
    assert fake.tables["annotations"][0]["response_id"] == "resp1"
    assert fake.tables["annotations"][0]["start_pos"] == 5
    assert fake.tables["evaluations"][1]["detail_json"]["change_reason"].startswith("Âm thanh")

    res = asyncio.run(dispatcher.submit_expert_final_review("asg1", "exp1", {
        "overall_band": 6.0, "criterion_scores": crit_payload, "annotations": ann_payload,
        "feedback": "Thí sinh đạt Band 6.0 nhờ giao tiếp tự nhiên và phát âm ổn, cần chú ý ngữ pháp.",
        "change_reason": "Âm thanh thu kém làm AI chấm thấp hơn năng lực thật.",
        "detail_json": detail_payload,
    }))
    assert res["overall_band"] == 6.0
    assert fake.tables["evaluations"][1]["status"] == "done"
    assert fake.tables["evaluations"][1]["detail_json"]["parts"]["part1"]["part_summary"] == "Chuyên gia nhận xét Part 1 ổn định."


def test_student_result_merge_overrides_stale_ai_and_preserves_backward_compat():
    ai_out = {
        "overall": {
            "overall_summary": "Your overall IELTS Speaking band is 4.0",
            "priority_actions": [{"focus": "AI focus", "why": "AI", "practice_activity": "AI act"}],
            "seven_day_plan": [{"day": 1, "task": "AI day 1"}],
        },
        "parts": {"part1": {"part": "part1", "part_summary": "AI part1", "answers": [{"question": "Q1", "relevance": "partial", "upgraded_answer": "AI upgrade"}]}},
        "criteria": {"fc": {"band": 4.0, "summary": "AI FC"}, "pr": {"band": 3.0, "summary": "AI P"}},
    }
    expert_eval = {
        "evaluator_type": "expert",
        "feedback": "Chuyên gia đánh giá đạt Band 6.0 toàn diện.",
        "detail_json": {
            "parts": {"part1": {"part_summary": "Expert part1", "answers": [{"question": "Q1", "relevance": "full"}]}},
            "overall": {"priority_actions": [{"focus": "Expert focus", "why": "E", "practice_activity": "Act"}]},
        },
    }
    expert_criteria = [{"code": "FC", "band": 6.0, "comment": "Expert FC"}, {"code": "P", "band": 6.0, "comment": "Expert P"}]

    merged = speaking_expert_merge.merge_expert_speaking_output(ai_out, expert_eval, expert_criteria)
    assert merged["overall"]["overall_summary"] == "Chuyên gia đánh giá đạt Band 6.0 toàn diện."
    assert merged["overall"]["priority_actions"][0]["focus"] == "Expert focus"
    assert merged["parts"]["part1"]["part_summary"] == "Expert part1"
    assert merged["parts"]["part1"]["answers"][0]["relevance"] == "full"
    assert merged["parts"]["part1"]["answers"][0]["upgraded_answer"] == "AI upgrade"
    assert merged["criteria"]["pr"]["band"] == 6.0
    assert merged["criteria"]["pr"]["summary"] == "Expert P"

    # Backward compatibility: detail_json is None -> still overrides overall_summary without crashing
    legacy_merged = speaking_expert_merge.merge_expert_speaking_output(
        ai_out, {"evaluator_type": "expert", "feedback": "Legacy expert feedback", "detail_json": None}, expert_criteria
    )
    assert legacy_merged["overall"]["overall_summary"] == "Legacy expert feedback"
    assert legacy_merged["parts"]["part1"]["part_summary"] == "AI part1"
