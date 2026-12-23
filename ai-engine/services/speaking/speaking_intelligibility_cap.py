"""
Band ceiling when the audio does not support the transcript (BR-24).

FC, LR and GRA are judged from Whisper's transcript, and Whisper's language model smooths broken
speech into fluent text. The phoneme channel listens without a language model, so when a clean
recording matches its own transcript badly, the learner was hard to understand and the transcript
overstates them. Then no criterion may rise above what the audio supports.

A noisy or clipped recording is the recording's fault, not the learner's: it keeps the P cap and
the re-record hint of the pronunciation rubric and gets no ceiling here.

Loosened 2026-12-22 after a check on 95 public mock tests with a teacher's band: the old rule
(up to 85% clear words, either measure enough) capped 88 of them, 18 of 24 at band 8 or above
included. The phoneme channel ranks speakers worse than Whisper's confidence does, so it may only
veto a transcript that is clearly unsupported: both measures must be low. Still PROVISIONAL.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass

from services.speaking.audio_signal import AudioQuality
from services.speaking.phoneme_comparison import ComparisonSummary

# (clear-word ratio, phoneme accuracy, highest band allowed when BOTH are below), strictest first.
_CEILINGS = ((0.35, 0.5, 4.0), (0.5, 0.6, 5.0))
_MIN_WORDS = 30                 # fewer words: the comparison itself is too thin to judge
_MIN_SNR_DB = 10.0
_MAX_CLIPPING = 0.01
_NOISY_SOFT_CAP = 6.0
_NOISY_SEVERE_CLEAR = 0.55
_NOISY_SEVERE_ACCURACY = 0.45


@dataclass(frozen=True)
class Intelligibility:
    clear_word_ratio: float
    phoneme_accuracy: float
    max_band: float | None      # None: the audio supports the transcript, no ceiling
    audio_quality_warning: str | None = None

    def as_dict(self) -> dict:
        return {**asdict(self), "note": self.note()}

    def note(self) -> str | None:
        if self.audio_quality_warning and self.max_band is not None:
            return (
                f"Bản ghi nhiều tạp âm hoặc vỡ tiếng và chỉ khớp {round(self.phoneme_accuracy * 100)}% âm vị "
                f"({round(self.clear_word_ratio * 100)}% từ nghe rõ), nên điểm mỗi tiêu chí tạm giới hạn tối đa "
                f"{self.max_band:.1f}. Hãy ghi âm lại ở nơi yên tĩnh hơn."
            )
        if self.audio_quality_warning:
            return (
                "Chất lượng âm thanh thấp (nhiều tạp âm hoặc micro bị rè) — kết quả có thể chưa phản ánh đúng "
                "phát âm thực tế; khuyến nghị ghi âm lại ở nơi yên tĩnh."
            )
        if self.max_band is None:
            return None
        return (
            f"Chỉ {round(self.clear_word_ratio * 100)}% từ được nghe rõ nên hệ thống không tin được "
            f"transcript; điểm mỗi tiêu chí tối đa {self.max_band:.1f}."
        )


def measure_intelligibility(comparison: ComparisonSummary, quality: AudioQuality) -> Intelligibility:
    clear, accuracy = comparison.clear_word_ratio, comparison.phoneme_accuracy
    if comparison.word_count < _MIN_WORDS:
        return Intelligibility(round(clear, 3), round(accuracy, 3), None, None)

    noisy_or_clipped = quality.snr_db < _MIN_SNR_DB or quality.clipping_ratio > _MAX_CLIPPING
    if noisy_or_clipped:
        # Option A (RT-UX-02): luôn cảnh báo chất lượng thu âm thấp; chỉ soft cap <= 6.0 khi phoneme/clear cực thấp
        ceiling = _NOISY_SOFT_CAP if (clear < _NOISY_SEVERE_CLEAR or accuracy < _NOISY_SEVERE_ACCURACY) else None
        return Intelligibility(round(clear, 3), round(accuracy, 3), ceiling, "low_audio_quality")

    ceiling = next((limit for min_clear, min_accuracy, limit in _CEILINGS
                    if clear < min_clear and accuracy < min_accuracy), None)
    return Intelligibility(round(clear, 3), round(accuracy, 3), ceiling, None)
