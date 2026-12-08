"""Tests cho System Prompt & Anti-Spoiler của Reading AI Tutor."""
from services.tutor.prompts import build_tutor_messages
from services.tutor.spoiler_guard import _AntiSpoilerStreamFilter, extract_spoiler_guard_data


def test_vi_and_en_prompts_enforce_exact_paragraph_tags():
    base_req = {
        "skill": "reading",
        "anti_spoiler_mode": "strict",
        "enable_reading_highlight": True,
        "context_text": "[Đoạn 1] Intro text.\n\n[Đoạn 5] When a higher-ranking wolf approaches...",
        "questions": [{"number": 13, "prompt": "Test Q13", "accepted_answers": ["FALSE"]}],
        "message": "Hướng dẫn câu 13",
    }

    vi_msgs = build_tutor_messages({**base_req, "language": "vi"})
    assert "TUYỆT ĐỐI KHÔNG tự bịa [Đoạn A]" in vi_msgs[0]["content"]
    assert "LUÔN giữ dấu ngoặc vuông [Đoạn" in vi_msgs[-2]["content"]

    en_msgs = build_tutor_messages({**base_req, "language": "en"})
    assert "NEVER default to [Paragraph A]" in en_msgs[0]["content"]
    assert "Always cite Reading locations with exact square-bracketed tags" in en_msgs[-2]["content"]


def test_spoiler_guard_preserves_numbered_and_lettered_tags():
    questions = [{
        "number": 13,
        "options": ["A. alpha wolf", "B. beta wolf"],
        "accepted_answers": ["B"],
    }]
    terms, letters = extract_spoiler_guard_data(questions)
    flt = _AntiSpoilerStreamFilter(terms, enabled=True, lang="vi", option_letters=letters)
    sample = "Xem [Đoạn 5] và [Đoạn B]. Thực ra beta wolf làm việc này nên đáp án là B."
    out = flt.feed(sample) + flt.flush()
    assert "[Đoạn 5]" in out
    assert "[Đoạn B]" in out
    assert "beta wolf" not in out.lower()
    assert "đáp án là B" not in out
