"""Trim and convert caller-owned chat turns."""
from __future__ import annotations

from voicerag.core.models import Turn


def trim_history(history: list[Turn], history_turns: int) -> list[Turn]:
    """Keep only the last `history_turns` turns."""
    if history_turns <= 0:
        return []
    return list(history[-history_turns:])


def turns_to_messages(history: list[Turn]) -> list[dict[str, str]]:
    """Convert turns into chat messages without using agno memory."""
    return [{"role": turn.role, "content": turn.text} for turn in history]
