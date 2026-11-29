"""
Applies every code-owned ceiling to the four criterion bands, after the LLM and before the reports.

The LLM grades the quality of what it reads; code knows what it cannot see: questions left
unanswered or off-topic (BR-23), audio that does not support the transcript (BR-24), a test too
short to show the band (BR-25), pauses the transcript hides (BR-29, FC only) and words Whisper
guessed (BR-30, LR and GRA only). The lowest applicable ceiling wins.
"""
from __future__ import annotations

from dataclasses import dataclass

from schemas.llm_output import AgentCriterionOutput
from services.speaking.answer_analysis import AnswerAnalysis, combine_quality
from services.speaking.phoneme_comparison import ComparisonSummary
from services.speaking.speaking_coverage_cap import Coverage, measure_coverage
from services.speaking.speaking_fluency_cap import FluencyLimits, measure_fluency
from services.speaking.speaking_intelligibility_cap import Intelligibility, measure_intelligibility
from services.speaking.speaking_length_cap import LengthLimits, measure_length
from services.speaking.speaking_transcript_trust_cap import TranscriptTrust, measure_transcript_trust


@dataclass(frozen=True)
class Ceilings:
    coverage: Coverage
    intelligibility: Intelligibility
    length: LengthLimits
    fluency: FluencyLimits
    transcript_trust: TranscriptTrust


def apply_ceilings(bands: dict[str, AgentCriterionOutput], spoken: list[AnswerAnalysis], question_count: int,
                   off_topic: int, comparison: ComparisonSummary, word_count: int,
                   metrics: dict | None = None, word_confidence: float = 1.0) -> Ceilings:
    """`bands` maps fc, lr, gra, pr to their outputs, changed in place.

    `metrics` is combine_metrics() output (FC audio ceiling); `word_confidence` is Whisper's mean
    word confidence (LR/GRA ceiling). Their defaults mean "no evidence, no ceiling".
    """
    ceilings = Ceilings(measure_coverage(len(spoken) - off_topic, question_count, off_topic),
                        measure_intelligibility(comparison, combine_quality(spoken)),
                        measure_length(spoken, word_count),
                        measure_fluency(metrics or {}),
                        measure_transcript_trust(word_confidence, word_count))
    language = (ceilings.length.language_max, ceilings.transcript_trust.language_max)
    per_criterion = {"fc": (ceilings.length.fc_max, ceilings.fluency.fc_max),
                     "lr": language, "gra": language, "pr": ()}
    shared = (ceilings.coverage.max_band, ceilings.intelligibility.max_band)
    for name, output in bands.items():
        for ceiling in (*shared, *per_criterion[name]):
            if ceiling is not None:
                output.band = min(output.band, ceiling)
    return ceilings
