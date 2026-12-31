"""Answer LLM adapter. The only generation module that imports agno."""
from __future__ import annotations

from collections.abc import AsyncIterator
from typing import Protocol
from uuid import uuid4

from voicerag.core.config import GenerationConfig, require_generation_runtime
from voicerag.infra.llm import build_model, task_model, record_usage


class TokenStreamer(Protocol):
    """Stream answer tokens for one prompt."""

    def stream(self, messages: list[dict[str, str]]) -> AsyncIterator[str]:
        """Yield content deltas."""


async def structured_answer(prompt, payload, schema, usage=None):
    """Use Agno's validated structured output without emitting intermediate events."""
    from agno.agent import Agent

    agent = Agent(model=task_model("generation"), system_message=prompt,
                  output_schema=schema, telemetry=False, markdown=False)
    result = await agent.arun(payload)
    record_usage(result, usage)
    if not isinstance(result.content, schema):
        raise RuntimeError("Invalid answer decision")
    return result.content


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
