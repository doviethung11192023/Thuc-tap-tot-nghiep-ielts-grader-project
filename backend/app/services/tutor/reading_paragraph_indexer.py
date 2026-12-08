"""Gắn chỉ mục đoạn văn ([Đoạn A] / [Đoạn 1]) cho bài Reading gửi sang AI Tutor, khớp 1-1 với Frontend."""
import re
from typing import List, Optional, Tuple

_BRACKETED_PARA_RE = re.compile(r"^\[(?:Đoạn|Paragraph)\s+([A-H]|[1-9]\d?)\]\s+([\s\S]+)$", re.I)
_EXPLICIT_LETTER_RE = re.compile(r"^(?:\[([A-H])\]|([A-H]))\s+([A-Z0-9“\"'(\[][\s\S]+)$")
_INLINE_B_SPLIT_RE = re.compile(
    r"(?:(?<=[.!?])|(?<=[.!?][\"'”’\)]))\s+(?=[B-H]\s+[A-Z0-9“\"'(\[])"
)
_INLINE_A_HEADER_RE = re.compile(
    r"^(.{0,180}?)(?:(?<=[\s–—\-:])|(?<=[a-zA-Z0-9]))A\s+([A-Z0-9“\"'(\[][\s\S]+)$"
)


def _match_letter_chunk(chunk: str) -> Optional[Tuple[bool, str, str]]:
    """Trả (has_brackets, label, body) nếu chunk bắt đầu bằng nhãn A..H."""
    m = _EXPLICIT_LETTER_RE.match(chunk)
    if not m:
        return None
    if m.group(1):
        return True, m.group(1), m.group(3).strip()
    return False, m.group(2), m.group(3).strip()


def format_reading_passage_for_tutor(passage: str) -> str:
    """Chuẩn hóa nội dung bài đọc Reading với nhãn [Đoạn A]..[Đoạn H] hoặc [Đoạn 1]..[Đoạn N]."""
    raw = (passage or "").strip()
    if not raw:
        return passage or ""

    chunks = [c.strip() for c in re.split(r"\r?\n\s*\r?\n", raw) if c.strip()]
    if len(chunks) <= 1 and "\n" in raw:
        chunks = [c.strip() for c in re.split(r"\r?\n", raw) if c.strip()]

    if len(chunks) > 1:
        parsed_letters = [_match_letter_chunk(c) for c in chunks]
        letter_hits = sum(1 for item in parsed_letters if item is not None)
        use_letter_labels = any(item and item[0] for item in parsed_letters) or letter_hits >= 2

        out: List[str] = []
        for idx, chunk in enumerate(chunks):
            already = _BRACKETED_PARA_RE.match(chunk)
            if already:
                out.append(chunk)
                continue
            item = parsed_letters[idx]
            if use_letter_labels and item is not None:
                _, label, body = item
                out.append(f"[Đoạn {label}] {body}")
            else:
                out.append(f"[Đoạn {idx + 1}] {chunk}")
        return "\n\n".join(out)

    inline_parts = [p.strip() for p in _INLINE_B_SPLIT_RE.split(raw) if p.strip()]
    if len(inline_parts) >= 2 and re.match(r"^B\s+", inline_parts[1]):
        out = []
        first = inline_parts[0]
        m_a = _INLINE_A_HEADER_RE.match(first)
        if m_a:
            lead = m_a.group(1).strip()
            if len(lead) > 2 and ". " not in lead:
                out.append(lead)
            out.append(f"[Đoạn A] {m_a.group(2).strip()}")
        else:
            out.append(f"[Đoạn A] {first}")

        for idx, part in enumerate(inline_parts[1:], start=1):
            m_b = re.match(r"^([B-H])\s+([\s\S]+)$", part)
            if m_b:
                out.append(f"[Đoạn {m_b.group(1)}] {m_b.group(2).strip()}")
            else:
                out.append(f"[Đoạn {idx + 1}] {part}")
        return "\n\n".join(out)

    if _BRACKETED_PARA_RE.match(raw):
        return raw
    return f"[Đoạn 1] {raw}"
