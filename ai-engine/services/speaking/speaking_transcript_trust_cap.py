"""
LR and GRA ceiling when Whisper itself is unsure of the transcript (BR-30).

LR and GRA are graded on the transcript, and Whisper does not write what it cannot hear: on unclear
speech its language model guesses a likely word and repairs the grammar around it. The words it
guessed carry low confidence, so a low mean word confidence means part of the vocabulary and grammar
being graded was supplied by the ASR, not the learner. Then LR and GRA may not rise above what the
transcript can vouch for. FC (audio measures, BR-29) and P (code band) have their own evidence.

Applies only when there are at least 30 words, so a few uncertain words do not decide it.

PROVISIONAL thresholds, set 2026-11-30 until teacher bands exist.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass

# (mean word confidence below, highest LR/GRA band), strictest first.
_CEILINGS = ((0.80, 5.0), (0.85, 6.0))
_MIN_WORDS = 30


@dataclass(frozen=True)
class TranscriptTrust:
    mean_word_confidence: float
    word_count: int
    language_max: float | None      # LR and GRA; None: the transcript is trusted, no ceiling

    def as_dict(self) -> dict:
        return {**asdict(self), "note": self.note()}

    def note(self) -> str | None:
        if self.language_max is None:
            return None
        return (f"Hệ thống nhận dạng giọng nói chỉ chắc chắn trung bình {round(self.mean_word_confidence * 100)}% "
                f"với các từ nghe được, nên một phần từ vựng và ngữ pháp trong transcript có thể do máy đoán; "
                f"LR và GRA tối đa {self.language_max:.1f}.")


def measure_transcript_trust(mean_confidence: float, word_count: int) -> TranscriptTrust:
    ceiling = next((band for below, band in _CEILINGS if mean_confidence < below), None) \
        if word_count >= _MIN_WORDS else None
    return TranscriptTrust(round(mean_confidence, 3), word_count, ceiling)
