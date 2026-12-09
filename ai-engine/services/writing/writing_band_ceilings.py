"""
Code-owned band ceilings for Writing, applied after the LLM grades and before synthesis (spec 009).

The LLM grades the quality of whatever was written and ignores how much is missing: a 55-word
introduction got 8.0 because CC, LR and GRA judged a well-written fragment and the average pulled
TA back up. Code knows what the LLM does not enforce: length (BR-26), an unfinished last sentence
and an essay with no paragraphs (BR-27). The LLM only reports facts it alone can see (off-topic,
missing conclusion or overview) as `task_flags`; code turns them into ceilings. The lowest ceiling
of a criterion wins, and the overall band is recomputed from the capped bands.

PROVISIONAL thresholds, set 2026-11-30 until teacher-graded data exists. Tightened the same day
after the leniency eval (a 167-word essay cut mid-body still got 6.0): an unfinished essay (ends
mid-sentence, or Task 2 without a conclusion) also caps CC at 5.0, since it has no complete
progression; and the r<0.8 tier caps CC/LR/GRA at 5.5 instead of 6.0. Tightened again the same
day (an off-topic essay still scored 4.5 and a 55-word intro 4.0): fully off-topic caps CC/LR/GRA
at 3.0 instead of 5.0, and the r<0.3 tier caps CC/LR/GRA at 3.5 instead of 4.0.
"""
from __future__ import annotations

from dataclasses import dataclass, replace

from schemas.llm_output import AllAgentOutputs
from schemas.tool_output import ProcessedEssay
from services.llm.prompt_builder import MIN_WORDS

CRITERIA = ("ta", "cc", "lr", "gra")
_NAMES = {"ta": "TA", "cc": "CC", "lr": "LR", "gra": "GRA"}

# ≤ this many words: nothing to grade, every criterion gets band 1.0 (IELTS rates ≤ 20 words at Band 1).
_TOO_SHORT_WORDS = 20
# Below this many tenths of the minimum (Task 1 < 30, Task 2 < 50 words): every criterion gets 2.0.
# Both flat tiers are decided without the LLM (writing_length_shortcut); set 2026-12-09.
_VERY_SHORT_TENTHS = 2
# (word count below this many tenths of the minimum, TA ceiling, ceiling of CC/LR/GRA or None).
# Integer tenths so 75/250 is exactly 0.3 and falls into the next tier, never rounding noise.
_WORD_TIERS = ((3, 3.0, 3.5), (6, 4.0, 5.0), (8, 5.0, 5.5), (10, 5.5, None))
_UNFINISHED_TA = 5.0
_UNFINISHED_CC = 5.0            # mid-sentence end or no conclusion: the essay has no complete progression
_SINGLE_PARAGRAPH_MIN_WORDS = 100
_SINGLE_PARAGRAPH_CC = 5.0
_OFF_TOPIC_FULLY_TA, _OFF_TOPIC_FULLY_OTHERS = 2.0, 3.0
_OFF_TOPIC_PARTLY_TA = 5.0
_MISSING_ENDING_TA = 5.0        # Task 2 without a conclusion, Task 1 without an overview

# Closing quotes and brackets that may follow the final full stop: `He said "no."` ends properly.
_CLOSERS = "\"'”’»)]}"
_SENTENCE_END = ".!?"


@dataclass(frozen=True)
class WritingCeiling:
    criterion: str          # ta | cc | lr | gra
    max_band: float
    rule: str               # too_short | very_short | word_count | unfinished_sentence | single_paragraph | off_topic_* | ...
    note: str               # Vietnamese reason shown to the learner
    lowered: bool = False   # set by apply: the LLM band was above this ceiling

    def as_dict(self) -> dict:
        return {"criterion": self.criterion, "max_band": self.max_band, "rule": self.rule,
                "note": self.note, "lowered": self.lowered}


@dataclass(frozen=True)
class WritingCeilings:
    items: tuple[WritingCeiling, ...] = ()

    def for_criterion(self, criterion: str) -> list[WritingCeiling]:
        return [item for item in self.items if item.criterion == criterion]

    def as_dict(self) -> list[dict]:
        return [item.as_dict() for item in self.items]


def ends_mid_sentence(essay_text: str) -> bool:
    """True when the last visible character (closing quotes/brackets skipped) is not . ! or ?"""
    tail = essay_text.rstrip().rstrip(_CLOSERS).rstrip()
    return bool(tail) and tail[-1] not in _SENTENCE_END


def _every(criteria: tuple[str, ...], band: float, rule: str, note: str) -> list[WritingCeiling]:
    return [WritingCeiling(c, band, rule, note) for c in criteria]


def flat_length_ceilings(task: str, word_count: int) -> list[WritingCeiling]:
    """The same band on every criterion when the essay is too short to grade; [] otherwise.
    Non-empty means the result is known before any LLM call."""
    minimum = MIN_WORDS[task]
    if word_count <= _TOO_SHORT_WORDS:
        return _every(CRITERIA, 1.0, "too_short",
                      f"Bài chỉ có {word_count} từ, chưa đủ để chấm nên mọi tiêu chí là 1.0.")
    if word_count * 10 < minimum * _VERY_SHORT_TENTHS:
        return _every(CRITERIA, 2.0, "very_short",
                      f"Bài chỉ có {word_count}/{minimum} từ, quá ngắn để thể hiện năng lực "
                      f"nên mọi tiêu chí là 2.0.")
    return []


def _length_ceilings(task: str, word_count: int) -> list[WritingCeiling]:
    minimum = MIN_WORDS[task]
    flat = flat_length_ceilings(task, word_count)
    if flat:
        return flat
    for tenths, ta_max, others_max in _WORD_TIERS:
        if word_count * 10 < minimum * tenths:
            stem = f"Bài có {word_count}/{minimum} từ nên"
            items = [WritingCeiling("ta", ta_max, "word_count", f"{stem} TA tối đa {ta_max:.1f}.")]
            if others_max is not None:
                items += _every(CRITERIA[1:], others_max, "word_count",
                                f"{stem} CC, LR, GRA tối đa {others_max:.1f}.")
            return items
    return []


def _flag_ceilings(task: str, flags: object) -> list[WritingCeiling]:
    """Flags the LLM returns; missing or wrongly typed flags are ignored (older prompts send none)."""
    if not isinstance(flags, dict):
        return []
    items: list[WritingCeiling] = []
    off_topic = flags.get("off_topic")
    off_topic = off_topic.strip().lower() if isinstance(off_topic, str) else None
    if off_topic == "fully":
        note = "Bài lạc đề hoàn toàn"
        items.append(WritingCeiling("ta", _OFF_TOPIC_FULLY_TA, "off_topic_fully",
                                    f"{note} nên TA tối đa {_OFF_TOPIC_FULLY_TA:.1f}."))
        items += _every(CRITERIA[1:], _OFF_TOPIC_FULLY_OTHERS, "off_topic_fully",
                        f"{note} nên CC, LR, GRA tối đa {_OFF_TOPIC_FULLY_OTHERS:.1f}.")
    elif off_topic == "partly":
        items.append(WritingCeiling("ta", _OFF_TOPIC_PARTLY_TA, "off_topic_partly",
                                    f"Bài lạc đề một phần nên TA tối đa {_OFF_TOPIC_PARTLY_TA:.1f}."))
    if task == "task2" and flags.get("has_conclusion") is False:
        items.append(WritingCeiling("ta", _MISSING_ENDING_TA, "no_conclusion",
                                    f"Bài không có kết luận nên TA tối đa {_MISSING_ENDING_TA:.1f}."))
        items.append(WritingCeiling("cc", _UNFINISHED_CC, "no_conclusion",
                                    f"Bài chưa viết xong (không có kết luận) nên thiếu mạch hoàn chỉnh, "
                                    f"CC tối đa {_UNFINISHED_CC:.1f}."))
    if task == "task1" and flags.get("has_overview") is False:
        items.append(WritingCeiling("ta", _MISSING_ENDING_TA, "no_overview",
                                    f"Bài không có câu tổng quan (overview) nên TA tối đa {_MISSING_ENDING_TA:.1f}."))
    return items


def measure_writing_ceilings(task: str, word_count: int, paragraph_count: int, essay_text: str,
                             flags: object = None) -> WritingCeilings:
    """Every ceiling that applies to this essay; pure, no network. `task` is task1 or task2."""
    items = _length_ceilings(task, word_count)
    if word_count > _TOO_SHORT_WORDS and ends_mid_sentence(essay_text):
        items.append(WritingCeiling("ta", _UNFINISHED_TA, "unfinished_sentence",
                                    f"Bài dừng giữa câu (chưa viết xong) nên TA tối đa {_UNFINISHED_TA:.1f}."))
        items.append(WritingCeiling("cc", _UNFINISHED_CC, "unfinished_sentence",
                                    f"Bài chưa viết xong (dừng giữa câu) nên thiếu mạch hoàn chỉnh, "
                                    f"CC tối đa {_UNFINISHED_CC:.1f}."))
    if paragraph_count == 1 and word_count >= _SINGLE_PARAGRAPH_MIN_WORDS:
        items.append(WritingCeiling("cc", _SINGLE_PARAGRAPH_CC, "single_paragraph",
                                    f"Bài {word_count} từ nhưng không chia đoạn nên CC tối đa "
                                    f"{_SINGLE_PARAGRAPH_CC:.1f}."))
    items += _flag_ceilings(task, flags)
    return WritingCeilings(tuple(items))


def apply_writing_ceilings(outputs: AllAgentOutputs, ceilings: WritingCeilings) -> WritingCeilings:
    """Caps each criterion of `outputs` in place (overall_band recomputes from them).

    A lowered criterion gets the reason of its strictest ceiling at the start of its summary.
    Returns the ceilings with `lowered` set on each rule that was below the LLM's band.
    """
    original = {criterion: getattr(outputs, criterion).band for criterion in CRITERIA}
    for criterion in CRITERIA:
        items = ceilings.for_criterion(criterion)
        if not items:
            continue
        output = getattr(outputs, criterion)
        strictest = min(items, key=lambda item: item.max_band)
        if output.band > strictest.max_band:
            # A new object: the four criteria may share one instance (tests, fallbacks).
            setattr(outputs, criterion, replace(output, band=strictest.max_band,
                                                summary=f"{strictest.note} {output.summary}".strip()))
    return WritingCeilings(tuple(replace(item, lowered=original[item.criterion] > item.max_band)
                                 for item in ceilings.items))


def visible_paragraph_count(processed: ProcessedEssay) -> int:
    """Paragraphs as the learner sees them. The preprocessor splits only on blank lines, but many
    learners press Enter once between paragraphs; counting non-empty lines too keeps the
    single-paragraph ceiling from capping an essay that is visibly paragraphed."""
    lines = [line for line in processed.essay_raw.splitlines() if line.strip()]
    return max(len(processed.paragraphs), len(lines))


def cap_graded_essay(task: str, processed: ProcessedEssay, outputs: AllAgentOutputs) -> WritingCeilings:
    """Pipeline entry: measure from the preprocessed essay and the LLM flags, then cap `outputs`."""
    ceilings = measure_writing_ceilings(task, processed.word_count, visible_paragraph_count(processed),
                                        processed.essay_raw, outputs.task_flags)
    return apply_writing_ceilings(outputs, ceilings)
