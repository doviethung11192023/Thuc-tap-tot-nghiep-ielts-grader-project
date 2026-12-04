"""Stateful SSE stream filter for validating & stripping [[nav:...]], [[spotlight:...]], [[tour:...]] tags."""
import re
from typing import Dict, Iterable, List

_OPEN_TAG_RE = re.compile(r"\[\s*\[\s*(?:nav|spotlight|tour)\s*:", re.IGNORECASE)
_CLOSE_TAG_RE = re.compile(r"\]\s*\]")
_TRAILING_PARTIAL_OPEN_RE = re.compile(
    r"\[\s*(?:\[\s*(?:(?:nav|spotlight|tour)\s*:?|[nst][a-z]{0,9})?)?$",
    re.IGNORECASE,
)
_TAG_RE = re.compile(
    r"^\[\s*\[\s*(nav|spotlight|tour)\s*:\s*([^|\]]+?)(?:\|([^\]]*))?\s*\]\s*\]$",
    re.IGNORECASE,
)
_VALID_TAB_QUERY_RE = re.compile(r"^\?tab=[a-z0-9_-]{1,32}$", re.IGNORECASE)

_DEFAULT_LABELS = {
    "nav": "Mở trang",
    "spotlight": "Soi vị trí",
    "tour": "Xem hướng dẫn",
}


class _GuideActionStreamFilter:
    """Buffers partial [[...]] tags across token chunks, emits safe prose, and collects whitelisted actions."""

    def __init__(
        self,
        allowed_routes: Iterable[str],
        allowed_targets: Iterable[str],
        allowed_tours: Iterable[str],
        max_actions: int = 3,
    ) -> None:
        self.allowed_routes = {str(r).split("?")[0].strip() for r in allowed_routes if str(r).strip()}
        self.allowed_targets = {str(t).strip() for t in allowed_targets if str(t).strip()}
        self.allowed_tours = {str(t).strip() for t in allowed_tours if str(t).strip()}
        self.max_actions = max_actions
        self._buf = ""
        self._seen: set[tuple[str, str]] = set()
        self.actions: List[Dict[str, str]] = []

    def _validate_and_collect(self, raw_tag: str) -> None:
        match = _TAG_RE.match(raw_tag.strip())
        if not match or len(self.actions) >= self.max_actions:
            return
        kind = match.group(1).lower()
        target_id = match.group(2).strip()
        raw_label = match.group(3) or _DEFAULT_LABELS[kind]
        label = re.sub(r"\s+", " ", re.sub(r"[<>\"'`]", "", raw_label)).strip()[:60]
        if not label:
            label = _DEFAULT_LABELS[kind]

        if kind == "nav":
            if "?" in target_id:
                base_route, query_part = target_id.split("?", 1)
                if base_route not in self.allowed_routes or not _VALID_TAB_QUERY_RE.match("?" + query_part):
                    return
            elif target_id not in self.allowed_routes:
                return
        elif kind == "spotlight":
            if target_id not in self.allowed_targets:
                return
        elif kind == "tour":
            if target_id not in self.allowed_tours:
                return

        key = (kind, target_id)
        if key in self._seen:
            return
        self._seen.add(key)
        self.actions.append({"type": kind, "id": target_id, "label": label})

    def feed(self, chunk: str) -> str:
        if not chunk:
            return ""
        self._buf += chunk
        out_parts: List[str] = []

        while self._buf:
            open_match = _OPEN_TAG_RE.search(self._buf)
            if not open_match:
                partial = _TRAILING_PARTIAL_OPEN_RE.search(self._buf)
                if partial:
                    out_parts.append(self._buf[: partial.start()])
                    self._buf = self._buf[partial.start() :]
                else:
                    out_parts.append(self._buf)
                    self._buf = ""
                break

            idx = open_match.start()
            if idx > 0:
                out_parts.append(self._buf[:idx])
                self._buf = self._buf[idx:]

            close_match = _CLOSE_TAG_RE.search(self._buf, open_match.end() - idx)
            if not close_match:
                # Guard against runaway unclosed "[[" / "[ ["
                if len(self._buf) > 240:
                    self._buf = ""
                break

            raw_tag = self._buf[: close_match.end()]
            self._validate_and_collect(raw_tag)
            self._buf = self._buf[close_match.end() :]

        return "".join(out_parts)

    def flush(self) -> str:
        if not self._buf:
            return ""
        # Strip any incomplete "[[" or "[ [nav:..." fragment left at stream end
        if _OPEN_TAG_RE.match(self._buf) or re.match(r"^\[\s*\[", self._buf):
            self._buf = ""
            return ""
        rem = self._buf
        self._buf = ""
        return rem
