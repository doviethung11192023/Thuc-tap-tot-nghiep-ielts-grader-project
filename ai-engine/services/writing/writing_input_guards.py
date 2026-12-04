"""Code-owned guardrails for IELTS Writing (non-English, repetition, prompt copy, Task 1 factual inversion)."""
from __future__ import annotations

from dataclasses import dataclass, field
from difflib import SequenceMatcher
import re
import unicodedata
from typing import TYPE_CHECKING, Callable

if TYPE_CHECKING:
    from schemas.llm_output import AllAgentOutputs
    from services.writing.key_point_checker import KeyPointCheck

_EDGE_PUNCT = ".,;:!?\"'()[]{}<>-–—/"
_LOANWORDS = frozenset({
    "café", "naïve", "résumé", "cliché", "fiancé", "fiancée", "façade",
    "élite", "déjà", "vis-à-vis", "touché", "entrée", "protégé", "risqué",
    "passé", "crème", "éclair", "rôle", "coöperate", "über", "señor",
})
_NON_ENGLISH_ALLOWED_RANGES = (
    (0x2000, 0x206F),  # general punctuation (‘ ’ “ ” – — … •)
    (0x20A0, 0x20CF),  # currency symbols (€, £, ₫...)
)
_NON_ENGLISH_ALLOWED_CHARS = frozenset("°ºª×÷±²³½¼¾")


@dataclass
class WritingGuardResult:
    overall_cap: float | None = None
    criterion_caps: dict[str, float] = field(default_factory=dict)
    raw_word_count: int = 0
    copied_prompt_words: int = 0
    copied_split_words: int = 0
    effective_word_count: int = 0
    non_english_ratio: float = 0.0
    repetition_ratio: float = 0.0
    warnings: list[str] = field(default_factory=list)

    def prompt_notice(self) -> str:
        notes: list[str] = []
        if "non_english_content" in self.warnings:
            notes.append(
                f"GUARD NOTICE: {round(self.non_english_ratio * 100)}% of tokens are non-English/emoji (>30%); "
                "all IELTS criteria are capped at Band 1.0."
            )
        if "excessive_repetition" in self.warnings:
            notes.append(
                f"GUARD NOTICE: {round(self.repetition_ratio * 100)}% repeated content (>=60%); "
                "Coherence & Cohesion <= 3.0, Lexical Resource <= 4.0, Grammatical Range <= 4.0."
            )
        if self.copied_prompt_words > 0:
            notes.append(
                f"GUARD NOTICE: {self.copied_prompt_words} words copied verbatim (>=85% match) from the question prompt "
                f"were excluded; effective original word count = {self.effective_word_count}."
            )
        return "\n".join(notes)

    def to_dict(self) -> dict:
        return {
            "overall_cap": self.overall_cap,
            "criterion_caps": dict(self.criterion_caps),
            "raw_word_count": self.raw_word_count,
            "copied_prompt_words": self.copied_prompt_words,
            "effective_word_count": self.effective_word_count,
            "non_english_ratio": round(self.non_english_ratio, 3),
            "repetition_ratio": round(self.repetition_ratio, 3),
            "warnings": list(self.warnings),
        }


def _is_non_english_token(token: str) -> bool:
    stripped = token.strip(_EDGE_PUNCT)
    if not stripped:
        return False
    low = stripped.lower()
    if low in _LOANWORDS:
        return False
    for ch in stripped:
        code = ord(ch)
        if code <= 0x007F or ch in _NON_ENGLISH_ALLOWED_CHARS:
            continue
        if any(lo <= code <= hi for lo, hi in _NON_ENGLISH_ALLOWED_RANGES):
            continue
        if unicodedata.category(ch) == "So" or code >= 0x1F000:
            return True
        if 0x00C0 <= code <= 0x024F or 0x1E00 <= code <= 0x1EFF:
            return True
        if code > 0x024F:
            return True
    return False


def _norm_sentence(text: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9\s]", " ", text.lower())).strip()


def _detect_repetition(essay: str) -> float:
    raw_sents = [s.strip() for s in re.split(r"[.!?\n;]+", essay) if s.strip()]
    norm_sents = [_norm_sentence(s) for s in raw_sents]
    norm_sents = [s for s in norm_sents if len(s.split()) >= 4]
    sent_rep = (1.0 - len(set(norm_sents)) / len(norm_sents)) if len(norm_sents) >= 4 else 0.0

    words = _norm_sentence(essay).split()
    ngram_rep = 0.0
    if len(words) >= 60:
        ngrams = [tuple(words[i:i + 8]) for i in range(len(words) - 7)]
        if ngrams:
            ngram_rep = 1.0 - len(set(ngrams)) / len(ngrams)
    return max(sent_rep, ngram_rep)


def _count_copied_prompt_words(
    title: str,
    essay: str,
    word_count_fn: Callable[[str], int],
) -> tuple[int, int]:
    """Return (copied_regex_words, copied_whitespace_words) matching >= 85% of prompt sentences."""
    if not title or not title.strip() or not essay or not essay.strip():
        return (0, 0)
    raw_refs = [s.strip() for s in re.split(r"(?<=[.!?])\s+|\n+", title) if s.strip()] + [title.strip()]
    refs: list[tuple[str, int, int]] = []
    seen_ref: set[str] = set()
    for r in raw_refs:
        nr = _norm_sentence(r)
        if len(nr.split()) >= 5 and nr not in seen_ref:
            seen_ref.add(nr)
            refs.append((nr, word_count_fn(r), len(r.split())))
    if not refs:
        return (0, 0)

    copied_regex = 0
    copied_split = 0
    for sent in re.split(r"(?<=[.!?])\s+|\n+", essay):
        sent = sent.strip()
        ns = _norm_sentence(sent)
        if len(ns.split()) < 5:
            continue
        if any(SequenceMatcher(None, ns, nr).ratio() >= 0.85 for nr, _, _ in refs):
            copied_regex += word_count_fn(sent)
            copied_split += len(sent.split())
            continue
        # Handle unpunctuated repeated pasting of prompt sentences inside a single run-on block
        max_hits_regex = 0
        max_hits_split = 0
        for nr, r_wc, r_sc in refs:
            if len(nr.split()) >= 6 and nr in ns:
                hits = ns.count(nr)
                max_hits_regex = max(max_hits_regex, hits * r_wc)
                max_hits_split = max(max_hits_split, hits * r_sc)
        copied_regex += min(word_count_fn(sent), max_hits_regex)
        copied_split += min(len(sent.split()), max_hits_split)
    return (copied_regex, copied_split)


def analyze_writing_input(
    title: str,
    essay: str,
    word_count_fn: Callable[[str], int],
) -> WritingGuardResult:
    """Inspect Writing essay for non-English spam, repetition, and prompt copying."""
    raw_tokens = essay.split()
    raw_wc = word_count_fn(essay)
    non_eng = sum(1 for tok in raw_tokens if _is_non_english_token(tok))
    non_eng_ratio = (non_eng / len(raw_tokens)) if raw_tokens else 0.0

    criterion_caps: dict[str, float] = {}
    warnings: list[str] = []
    overall_cap: float | None = None

    if (len(raw_tokens) >= 10 and non_eng_ratio > 0.30) or (len(raw_tokens) >= 4 and non_eng_ratio > 0.60):
        overall_cap = 1.0
        criterion_caps = {"ta": 1.0, "cc": 1.0, "lr": 1.0, "gra": 1.0}
        warnings.append("non_english_content")

    rep_ratio = _detect_repetition(essay)
    if rep_ratio >= 0.60:
        for k, v in (("cc", 3.0), ("lr", 4.0), ("gra", 4.0)):
            criterion_caps[k] = min(criterion_caps[k], v) if k in criterion_caps else v
        warnings.append("excessive_repetition")

    copied_regex, copied_split = _count_copied_prompt_words(title, essay, word_count_fn)
    effective_wc = max(0, raw_wc - copied_regex)

    return WritingGuardResult(
        overall_cap=overall_cap,
        criterion_caps=criterion_caps,
        raw_word_count=raw_wc,
        copied_prompt_words=copied_regex,
        copied_split_words=copied_split,
        effective_word_count=effective_wc,
        non_english_ratio=non_eng_ratio,
        repetition_ratio=rep_ratio,
        warnings=warnings,
    )


def apply_writing_caps(
    all_outputs: "AllAgentOutputs",
    guard: WritingGuardResult,
    key_check: "KeyPointCheck | None" = None,
) -> list[str]:
    """Clamp criterion bands before SynthesisService so overall_band and sub-levels stay aligned."""
    warnings = list(guard.warnings)
    if guard.overall_cap is not None:
        for attr in ("ta", "cc", "lr", "gra"):
            out = getattr(all_outputs, attr)
            out.band = min(out.band, guard.overall_cap)
    for attr, cap in guard.criterion_caps.items():
        out = getattr(all_outputs, attr)
        out.band = min(out.band, cap)

    if (
        key_check is not None
        and key_check.wrong_count > key_check.verified_accurate
        and key_check.wrong_count >= 1
    ):
        all_outputs.ta.band = min(all_outputs.ta.band, 4.0)
        warnings.append("task1_inaccurate_key_points")
    return warnings
