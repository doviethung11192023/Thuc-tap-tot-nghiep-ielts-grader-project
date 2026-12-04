"""
FC ceiling from what the audio shows about fluency (BR-29).

Whisper repairs speech: it drops fillers, smooths false starts and fixes grammar, so a halting
answer reads as fluent text and the LLM grades FC too high. The audio cannot be repaired: long and
frequent pauses (pause_ratio) and short runs of speech between pauses (mean_run_syllables) are
measured on the recording itself, so they set the FC ceiling.

Disfluency counted on the transcript (fillers, repetitions, self-corrections per 100 words) only
ever makes the ceiling stricter, never looser: Whisper drops many of them, so a clean transcript
proves nothing, while a messy one is real evidence. LR, GRA and P are not touched here.

Applies only to a sample long enough to measure: at least 1 minute of speech and 50 words.

PROVISIONAL thresholds, set 2026-11-30 until teacher bands exist: fluent tests measured pause_ratio
0.08–0.12 and mean run 11–22 syllables (no ceiling); a weak test 0.183 and 9.19 (6.0); a broken one
0.52 and 3.5 (4.0).
"""
from __future__ import annotations

from dataclasses import asdict, dataclass

# (minimum pause_ratio, mean_run_syllables below, highest FC band), strictest first.
_AUDIO_CEILINGS = ((0.40, 5.0, 4.0), (0.25, 8.0, 5.0), (0.18, 10.0, 6.0))
# (disfluencies per 100 words above, highest FC band), strictest first.
_DISFLUENCY_CEILINGS = ((15.0, 4.0), (8.0, 5.0), (5.0, 6.0))
_MIN_MINUTES = 1.0
_MIN_WORDS = 50


@dataclass(frozen=True)
class FluencyLimits:
    pause_ratio: float | None
    mean_run_syllables: float | None
    disfluency_per_100_words: float | None
    audio_max: float | None             # ceiling from the audio measures alone
    disfluency_max: float | None        # ceiling from the transcript counts alone
    fc_max: float | None                # the lower of the two; None: no ceiling

    def as_dict(self) -> dict:
        return {**asdict(self), "note": self.note()}

    def note(self) -> str | None:
        if self.fc_max is None:
            return None
        reasons = []
        if self.audio_max == self.fc_max:
            if self.pause_ratio is not None:
                reasons.append(f"bạn ngừng {round(self.pause_ratio * 100)}% thời gian nói")
            if self.mean_run_syllables is not None:
                reasons.append(f"trung bình chỉ nói được {self.mean_run_syllables:.1f} âm tiết giữa hai lần ngừng")
        if self.disfluency_max == self.fc_max:
            reasons.append(f"có {self.disfluency_per_100_words:.1f} lần ngập ngừng, lặp hoặc tự sửa "
                           f"trên 100 từ")
        return f"Bản ghi âm cho thấy {' và '.join(reasons)} nên FC tối đa {self.fc_max:.1f}."


def _audio_ceiling(pause_ratio: float | None, mean_run: float | None) -> float | None:
    return next((band for min_pause, min_run, band in _AUDIO_CEILINGS
                 if (pause_ratio is not None and pause_ratio >= min_pause)
                 or (mean_run is not None and mean_run < min_run)), None)


def _lowest(*bands: float | None) -> float | None:
    present = [band for band in bands if band is not None]
    return min(present) if present else None


def measure_fluency(metrics: dict) -> FluencyLimits:
    """`metrics` is combine_metrics() output; a missing key means that signal is ignored."""
    pause_ratio, mean_run = metrics.get("pause_ratio"), metrics.get("mean_run_syllables")
    words = metrics.get("word_count") or 0
    counted = [metrics.get(name) for name in ("filler_count", "repetition_count", "self_correction_count")]
    density = round(sum(c for c in counted if c is not None) / words * 100, 1) \
        if words and any(c is not None for c in counted) else None
    if metrics.get("speaking_minutes", 0.0) < _MIN_MINUTES or words < _MIN_WORDS:
        return FluencyLimits(pause_ratio, mean_run, density, None, None, None)
    audio_max = _audio_ceiling(pause_ratio, mean_run)
    disfluency_max = next((band for above, band in _DISFLUENCY_CEILINGS if density > above), None) \
        if density is not None else None
    return FluencyLimits(pause_ratio, mean_run, density, audio_max, disfluency_max,
                         _lowest(audio_max, disfluency_max))
