"""OpenAI-compatible model factory and agno stream adapter."""
import asyncio
import unittest
from types import SimpleNamespace

from voicerag.core.config import GenerationConfig
from voicerag.generation.llm import AgnoStreamer, build_model


def _config(**overrides) -> GenerationConfig:
    payload = dict(
        provider="openrouter",
        client="openai_like",
        model_id="z-ai/glm-5.3:free",
        base_url="https://openrouter.ai/api/v1",
        api_key_env="OPENROUTER_API_KEY",
        temperature=0.2,
        max_tokens=256,
        history_turns=4,
        refusal_text="I don't know.",
    )
    payload.update(overrides)
    return GenerationConfig(**payload)


class LlmFactoryTests(unittest.TestCase):
    def test_groq_openai_and_openrouter_build_openai_like(self) -> None:
        from agno.models.openai.like import OpenAILike

        cases = [
            _config(),
            _config(
                provider="openai",
                model_id="gpt-6-luna",
                base_url="https://api.openai.com/v1",
                api_key_env="OPENAI_API_KEY",
            ),
            _config(
                provider="groq",
                model_id="qwen/qwen3-32b",
                base_url="https://api.groq.com/openai/v1",
                api_key_env="GROQ_API_KEY",
            ),
        ]
        for config in cases:
            model = build_model(config, api_key="test-key")
            self.assertIsInstance(model, OpenAILike)
            self.assertEqual(model.id, config.model_id)
            self.assertEqual(str(model.base_url), config.base_url)

    def test_gemini_provider_builds_native_gemini_client(self) -> None:
        from agno.models.google import Gemini

        config = _config(
            provider="gemini",
            client="gemini",
            model_id="gemini-3.7-flash",
            base_url=None,
            api_key_env="GEMINI_API_KEY",
        )
        model = build_model(config, api_key="gemini-test-key")
        self.assertIsInstance(model, Gemini)
        self.assertEqual(model.id, "gemini-3.7-flash")
        self.assertEqual(model.api_key, "gemini-test-key")


class FakeAgent:
    def __init__(self, events: list[SimpleNamespace]) -> None:
        self.events = events
        self.cancelled: list[str] = []
        self.closed = False

    async def arun(self, messages, stream=True, stream_events=True, run_id=None):
        try:
            for event in self.events:
                yield event
        finally:
            self.closed = True

    async def acancel_run(self, run_id: str) -> bool:
        self.cancelled.append(run_id)
        return True


async def _collect(streamer: AgnoStreamer) -> list[str]:
    return [chunk async for chunk in streamer.stream([{"role": "user", "content": "hello"}])]


class AgnoStreamerTests(unittest.TestCase):
    def _streamer(self, events: list[SimpleNamespace]) -> tuple[AgnoStreamer, FakeAgent]:
        streamer = AgnoStreamer(_config(), api_key="test-key")
        agent = FakeAgent(events)
        streamer._agent = agent
        return streamer, agent

    def test_stream_raises_when_agno_yields_run_error(self) -> None:
        streamer, _agent = self._streamer(
            [SimpleNamespace(event="RunError", content="invalid api key")]
        )
        with self.assertRaises(RuntimeError) as raised:
            asyncio.run(_collect(streamer))
        self.assertIn("invalid api key", str(raised.exception))

    def test_stream_yields_run_content_deltas_only(self) -> None:
        streamer, _agent = self._streamer(
            [
                SimpleNamespace(event="RunStarted", content=None),
                SimpleNamespace(event="RunContent", content="Equity "),
                SimpleNamespace(event="RunContent", content=None, reasoning_content="thinking"),
                SimpleNamespace(event="RunContent", content="delivery is free."),
                SimpleNamespace(event="RunCompleted", content="Equity delivery is free."),
            ]
        )
        chunks = asyncio.run(_collect(streamer))
        self.assertEqual(chunks, ["Equity ", "delivery is free."])

    def test_stream_raises_when_model_returns_no_content(self) -> None:
        streamer, _agent = self._streamer(
            [
                SimpleNamespace(event="RunContent", content=None, reasoning_content="I should refuse."),
                SimpleNamespace(event="RunCompleted", content=None),
            ]
        )
        with self.assertRaises(RuntimeError) as raised:
            asyncio.run(_collect(streamer))
        self.assertIn("no speakable content", str(raised.exception).lower())

    def test_closing_stream_cancels_the_agno_run(self) -> None:
        streamer, agent = self._streamer(
            [
                SimpleNamespace(event="RunContent", content="one"),
                SimpleNamespace(event="RunContent", content="two"),
            ]
        )

        async def consume_one() -> None:
            agen = streamer.stream([{"role": "user", "content": "hello"}])
            first = await agen.__anext__()
            self.assertEqual(first, "one")
            await agen.aclose()

        asyncio.run(consume_one())
        self.assertTrue(agent.closed)
        self.assertEqual(len(agent.cancelled), 1)


if __name__ == "__main__":
    unittest.main()
