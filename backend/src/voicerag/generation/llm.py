"""Answer LLM adapter. The only generation module that imports agno."""
from __future__ import annotations

from collections.abc import AsyncIterator
from typing import Protocol
from uuid import uuid4

from voicerag.core.config import GenerationConfig, require_generation_runtime


class TokenStreamer(Protocol):
    """Stream answer tokens for one prompt."""

    def stream(self, messages: list[dict[str, str]]) -> AsyncIterator[str]:
        """Yield content deltas."""


def build_model(config: GenerationConfig, api_key: str):
    """Build an agno model from the resolved generation task."""
    if config.client == "gemini":
        from agno.models.google import Gemini

        return Gemini(
            id=config.model_id or "not-provided",
            api_key=api_key,
            temperature=config.temperature,
            max_output_tokens=config.max_tokens,
        )
    from agno.models.openai.like import OpenAILike

    return OpenAILike(
        id=config.model_id or "not-provided",
        api_key=api_key,
        base_url=config.base_url,
        temperature=None if config.reasoning_effort else config.temperature,
        reasoning_effort=config.reasoning_effort,
        **({"max_completion_tokens": config.max_tokens} if config.reasoning_effort else {"max_tokens": config.max_tokens}),
    )


class AgnoStreamer:
    """Stream one agno Agent run and cancel it if the caller stops reading."""

    def __init__(self, config: GenerationConfig, api_key: str) -> None:
        from agno.agent import Agent

        self._agent = Agent(
            model=build_model(config, api_key),
            markdown=False,
            telemetry=False,
        )

    async def stream(self, messages: list[dict[str, str]]) -> AsyncIterator[str]:
        from agno.run.agent import RunEvent

        run_id = str(uuid4())
        emitted = False
        stream = self._agent.arun(
            messages,
            stream=True,
            stream_events=True,
            run_id=run_id,
        )
        try:
            async for event in stream:
                event_name = getattr(event, "event", None)
                if event_name == RunEvent.run_error.value:
                    detail = getattr(event, "content", None) or "unknown error"
                    raise RuntimeError(f"Answer LLM failed: {detail}")
                if event_name == RunEvent.run_content.value:
                    content = getattr(event, "content", None)
                    if content:
                        emitted = True
                        yield str(content)
            if not emitted:
                raise RuntimeError("Answer LLM returned no speakable content")
        finally:
            aclose = getattr(stream, "aclose", None)
            if aclose is not None:
                await aclose()
            cancel = getattr(self._agent, "acancel_run", None)
            if cancel is not None:
                await cancel(run_id)


def default_streamer(config: GenerationConfig | None = None) -> AgnoStreamer:
    """Create the production streamer after checking model id and API key."""
    generation, api_key = require_generation_runtime(config)
    return AgnoStreamer(generation, api_key)
