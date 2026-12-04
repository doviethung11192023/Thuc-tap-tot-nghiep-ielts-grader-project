"""Làm sạch chuỗi kỹ thuật nội bộ của AI trước khi điền sẵn vào bản nháp Expert."""
import re

_REPLACEMENTS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"['\"]?channels_disagree['\"]?", re.IGNORECASE), "audio-transcript mismatch"),
    (re.compile(r"word\s+confidence\s+score", re.IGNORECASE), "recognition confidence level"),
    (re.compile(r"['\"]?audio_quality_low['\"]?", re.IGNORECASE), "low audio clarity"),
    (re.compile(r"internal server error", re.IGNORECASE), "system processing issue"),
    (re.compile(r"(?:openai|gemini)[^.\n]*error", re.IGNORECASE), "automated scoring issue"),
    (re.compile(r"traceback", re.IGNORECASE), "diagnostic trace"),
    (re.compile(r"exception:", re.IGNORECASE), "processing note:"),
]


def sanitize_ai_technical_tokens(text: str | None) -> str:
    """Thay thế mã lỗi/tên trường nội bộ của AI thành mô tả dễ hiểu, không khóa Pillar 1."""
    if not text:
        return ""
    cleaned = str(text)
    if cleaned.strip().lower() in ("none", "null", "todo"):
        return ""
    for pattern, replacement in _REPLACEMENTS:
        cleaned = pattern.sub(replacement, cleaned)
    # Collapse redundant whitespace while preserving paragraph newlines
    lines = [re.sub(r"[ \t]{2,}", " ", line).strip() for line in cleaned.splitlines()]
    return "\n".join(lines).strip()
