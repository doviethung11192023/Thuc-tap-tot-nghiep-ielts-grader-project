"""
Speaking test too short to grade: the band is decided in code and no LLM is called (set 2026-12-09).

The count is spoken words without fillers, averaged over every question of the test, skipped ones
included, so a one-part practice and a three-part Mock share one rule: under 3 words a question
gets 1.0 on every criterion, under 8 words a question gets 2.0. IELTS bands 1–2 describe little
or no rateable language, which is all such a test holds. Speech analysis (Whisper) still runs,
because the words have to be counted, but the criterion, part and overall LLM calls are skipped.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass

from settings.config import get_settings

# (average words a question below this, band on every criterion), strictest first.
_FLAT_TIERS = ((3.0, 1.0), (8.0, 2.0))
CRITERIA = ("fc", "lr", "gra", "pr")


@dataclass(frozen=True)
class ShortTest:
    band: float
    word_count: int
    question_count: int
    words_per_question: float

    def note(self) -> str:
        return (f"Cả bài chỉ nói {self.word_count} từ cho {self.question_count} câu hỏi "
                f"(trung bình {self.words_per_question:.1f} từ mỗi câu), chưa đủ để chấm "
                f"nên mọi tiêu chí là {self.band:.1f}.")

    def as_dict(self) -> dict:
        return {**asdict(self), "note": self.note()}


_ADVICE = ("Trả lời đầy đủ từng câu hỏi: Part 1 khoảng 2–4 câu mỗi câu hỏi, Part 2 nói liên tục 1–2 phút, "
           "Part 3 giải thích và cho ví dụ, thì bài mới được chấm đủ các tiêu chí.")


def measure_short_test(word_count: int, question_count: int) -> ShortTest | None:
    """The fixed band for a test too short to grade, or None when the LLM should grade it."""
    if question_count <= 0:
        return None
    per_question = word_count / question_count
    band = next((band for limit, band in _FLAT_TIERS if per_question < limit), None)
    if band is None:
        return None
    return ShortTest(band, word_count, question_count, round(per_question, 1))


def short_test_criteria(short: ShortTest) -> dict[str, dict]:
    """Same keys as the LLM criterion payload, so Core and the result page read it unchanged."""
    note = short.note()
    return {name: {"band": short.band, "summary": note, "strengths": [],
                   "issues": [{"point": note, "evidence": "", "recommendation": _ADVICE}],
                   "improvements": [_ADVICE]}
            for name in CRITERIA}


def short_test_overall(short: ShortTest) -> dict:
    return {"overall_summary": f"{short.note()} {_ADVICE}"}


def short_test_result(short: ShortTest, responses: list[dict], metrics: dict,
                      speech_seconds: float, total_seconds: float) -> dict:
    """The whole pipeline result: bands fixed in code, same keys as a graded result, no LLM model."""
    settings = get_settings()
    return {
        "no_speech": False, "pipeline": "length_rule", "short_test": short.as_dict(),
        "responses": responses, "criteria": short_test_criteria(short),
        "overall": short_test_overall(short), "speech_metrics": metrics, "parts": None,
        "model": None, "stt_model": settings.speech_stt_model, "phoneme_model": settings.speech_phoneme_model,
        "prompt_versions": {}, "speech_seconds": round(speech_seconds, 1), "total_seconds": round(total_seconds, 1),
    }
