"""Decide whether dense retrieval is strong enough to answer."""
from __future__ import annotations

from voicerag.core.models import ScoredChunk


def is_retrieval_confident(
    chunks: list[ScoredChunk],
    confidence_threshold: float | None,
) -> bool:
    """Return False for empty hits; otherwise apply the optional top-score gate."""
    if not chunks:
        return False
    if confidence_threshold is None:
        return True
    return chunks[0].score >= confidence_threshold
