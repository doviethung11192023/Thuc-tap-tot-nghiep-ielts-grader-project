"""
Keep the model's thinking-out-loud away from the Learner.

With thinking mode off, the model sometimes argues with itself inside a feedback field ("Actually, ...",
"Wait, ...", "Let's pick a clearer error"). It is not a separate reasoning channel that can be switched
off, so the text itself is checked. Quoted words are ignored: they belong to the Learner's essay.
"""
from __future__ import annotations

import re

_QUOTED = re.compile(r"(?<!\w)['‘\"“][^\n]{1,120}?['’\"”](?!\w)")

_THINKING_VERBS = (
    r"(?:look|re-?\w+|check|see|pick|find|choose|select|try|assume|focus|stick|keep|move|go|consider|think|"
    r"verify|count|use|ignore|skip|mark|treat|output|annotate)"
)
_SELF_TALK = re.compile(
    r"(?:^|[.!?…:]\s+|\n\s*)(?:"
    r"(?:no,\s+|oh,\s+)?wait\s*[,.!—–-]|actually,|hold on\b|hmm+\b|oh,|ok(?:ay)?,\s+(?:so|let)|scratch that|"
    r"on second thought|looking closer|re-?(?:checking|reading|evaluating|considering)\b)"
    rf"|\blet(?:['’]?s| me)\s+{_THINKING_VERBS}\b"
    rf"|\bI(?:['’]ll| will| should| need to| must| can(?:no|['’])t)\s+{_THINKING_VERBS}\b",
    re.IGNORECASE,
)
# The four criterion reports the rewrite step reads are internal: the Learner never sees that "feedback".
_INTERNAL_SOURCE = re.compile(
    r"\bexaminer(?:['’]s)? feedback\b"
    r"|\bfeedback (?:said|says|mention(?:s|ed)|highlight(?:s|ed)|flag(?:s|ged)|mark(?:s|ed)|list(?:s|ed))\b"
    r"|\b(?:given|per|according to|based on) the feedback\b"
    r"|\bthe (?:sub-)?examiner (?:viewed|marked|flagged|expected|treated)\b",
    re.IGNORECASE,
)
_SENTENCE = re.compile(r".+?(?:[.!?…]+['’\"”)]*(?=\s|$)|\n|$)", re.DOTALL)


def _without_quotes(text: str) -> str:
    return _QUOTED.sub("Q", text)


def has_self_talk(text: str) -> bool:
    """The model is debating with itself instead of explaining."""
    return bool(_SELF_TALK.search(_without_quotes(text or "")))


def cites_internal_feedback(text: str) -> bool:
    """The text justifies itself by the internal criterion reports instead of by a language rule."""
    return bool(_INTERNAL_SOURCE.search(_without_quotes(text or "")))


def strip_self_talk(text: str) -> str:
    """Text before the first self-talk sentence; everything after it is part of the same debate."""
    if not has_self_talk(text):
        return text
    kept = ""
    for sentence in _SENTENCE.findall(text):
        if has_self_talk(kept + sentence):
            break
        kept += sentence
    return kept.strip()
