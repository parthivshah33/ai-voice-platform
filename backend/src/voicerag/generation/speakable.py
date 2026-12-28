"""Strip markdown and URLs so answers stay speakable."""
from __future__ import annotations

import re

_URL = re.compile(r"https?://\S+|www\.\S+", re.IGNORECASE)
_MARKDOWN_LINK = re.compile(r"\[([^\]]+)\]\([^)]+\)")
_MARKERS = re.compile(r"[*_`#]+")
_INCOMPLETE_URL_TAIL = re.compile(
    r"(?:^|(?<=[\s(\[]))(?:https?://\S*|www\.\S*|https?:/?/?|www\.?|[hw]|ht|htt|http|https|ww|www)$",
    re.IGNORECASE,
)


def speakable_delta(text: str) -> str:
    """Remove markdown markers and URLs from one streamed chunk."""
    cleaned = _MARKDOWN_LINK.sub(r"\1", text)
    cleaned = _URL.sub("", cleaned)
    return _MARKERS.sub("", cleaned)


def speakable_text(text: str) -> str:
    """Return text with markdown markers and URLs removed."""
    return re.sub(r"\s+", " ", speakable_delta(text)).strip()


def _incomplete_markdown_start(text: str) -> int | None:
    start = text.rfind("[")
    if start < 0:
        return None
    if _MARKDOWN_LINK.search(text[start:]):
        return None
    return start


def _releasable_prefix(pending: str) -> tuple[str, str]:
    hold_at = len(pending)
    markdown_at = _incomplete_markdown_start(pending)
    if markdown_at is not None:
        hold_at = min(hold_at, markdown_at)
    url_match = _INCOMPLETE_URL_TAIL.search(pending)
    if url_match is not None:
        hold_at = min(hold_at, url_match.start())
    return pending[:hold_at], pending[hold_at:]


class SpeakableBuffer:
    """Hold incomplete URLs and markdown links across streamed chunks."""

    def __init__(self) -> None:
        self._pending = ""

    def push(self, delta: str) -> str:
        """Add one model delta and return the speakable text that is safe to emit."""
        self._pending += delta
        ready, self._pending = _releasable_prefix(self._pending)
        return speakable_delta(ready)

    def flush(self) -> str:
        """Clean and release any buffered tail at the end of the stream."""
        ready = speakable_delta(self._pending)
        self._pending = ""
        return ready
