"""Pace DeepEval Gemini requests to stay within the configured quota."""
from __future__ import annotations

import asyncio
import threading
import time

from deepeval.models import GeminiModel


class PacedGeminiModel(GeminiModel):
    """Space requests across sync and async DeepEval calls."""

    def __init__(self, *, requests_per_minute: int, **kwargs):
        super().__init__(**kwargs)
        if requests_per_minute < 1:
            raise ValueError("requests_per_minute must be positive")
        self._interval = 60.0 / requests_per_minute
        self._next_request = 0.0
        self._lock = threading.Lock()

    def _reserve_delay(self) -> float:
        with self._lock:
            now = time.monotonic()
            slot = max(now, self._next_request)
            self._next_request = slot + self._interval
            return slot - now

    def generate(self, *args, **kwargs):
        time.sleep(self._reserve_delay())
        return super().generate(*args, **kwargs)

    async def a_generate(self, *args, **kwargs):
        await asyncio.sleep(self._reserve_delay())
        return await super().a_generate(*args, **kwargs)
