"""answer() refusal gate, streaming, history trim, and cancellation."""
import asyncio
import unittest
from collections.abc import AsyncIterator

from voicerag.core.config import GenerationConfig, load_tenant_config
from voicerag.core.models import Chunk, RetrievalResult, ScoredChunk, Turn
from voicerag.generation.answer import answer


def _config() -> GenerationConfig:
    return GenerationConfig(
        provider="openrouter",
        client="openai_like",
        model_id="test-model",
        base_url="https://openrouter.ai/api/v1",
        api_key_env="OPENROUTER_API_KEY",
        temperature=0.2,
        max_tokens=256,
        history_turns=2,
        refusal_text="I don't know.",
    )


def _result(*, confident: bool) -> RetrievalResult:
    chunk = Chunk(
        chunk_id="c1",
        tenant_id="zerodha",
        source_type="website",
        url="https://example.com/charges",
        title="Charges",
        context="Charges",
        text="Equity delivery is free.",
        tokens=4,
        chunk_index=0,
    )
    return RetrievalResult(
        query="delivery brokerage",
        chunks=[ScoredChunk(chunk=chunk, score=0.9)],
        is_confident=confident,
    )


class FakeStreamer:
    def __init__(self, tokens: list[str] | None = None) -> None:
        self.tokens = tokens or ["Equity ", "delivery is free."]
        self.calls = 0
        self.closed = False
        self.messages = None

    async def stream(self, messages: list[dict[str, str]]) -> AsyncIterator[str]:
        self.calls += 1
        self.messages = messages
        try:
            for token in self.tokens:
                yield token
                await asyncio.sleep(0)
        finally:
            self.closed = True


async def _collect(iterator: AsyncIterator[str]) -> list[str]:
    return [chunk async for chunk in iterator]


class AnswerTests(unittest.TestCase):
    def test_unconfident_retrieval_yields_refusal_and_skips_llm(self) -> None:
        streamer = FakeStreamer()
        chunks = asyncio.run(
            _collect(
                answer(
                    "zerodha",
                    "delivery brokerage",
                    _result(confident=False),
                    [],
                    config=_config(),
                    streamer=streamer,
                    tenant=load_tenant_config("zerodha"),
                )
            )
        )
        self.assertEqual(chunks, ["I don't know."])
        self.assertEqual(streamer.calls, 0)

    def test_confident_retrieval_streams_fake_tokens(self) -> None:
        streamer = FakeStreamer()
        chunks = asyncio.run(
            _collect(
                answer(
                    "zerodha",
                    "delivery brokerage",
                    _result(confident=True),
                    [],
                    config=_config(),
                    streamer=streamer,
                    tenant=load_tenant_config("zerodha"),
                )
            )
        )
        self.assertEqual("".join(chunks), "Equity delivery is free.")
        self.assertEqual(streamer.calls, 1)

    def test_answer_trims_history_to_history_turns(self) -> None:
        streamer = FakeStreamer(["ok"])
        history = [
            Turn(role="user", text="one"),
            Turn(role="assistant", text="two"),
            Turn(role="user", text="three"),
        ]
        asyncio.run(
            _collect(
                answer(
                    "zerodha",
                    "delivery brokerage",
                    _result(confident=True),
                    history,
                    config=_config(),
                    streamer=streamer,
                    tenant=load_tenant_config("zerodha"),
                )
            )
        )
        roles_and_text = [(item["role"], item["content"]) for item in streamer.messages]
        self.assertNotIn(("user", "one"), roles_and_text)
        self.assertIn(("assistant", "two"), roles_and_text)
        self.assertIn(("user", "three"), roles_and_text)

    def test_closing_answer_iterator_stops_the_stream(self) -> None:
        streamer = FakeStreamer(["one", "two", "three"])

        async def consume_one() -> None:
            agen = answer(
                "zerodha",
                "delivery brokerage",
                _result(confident=True),
                [],
                config=_config(),
                streamer=streamer,
                tenant=load_tenant_config("zerodha"),
            )
            first = await agen.__anext__()
            self.assertEqual(first, "one")
            await agen.aclose()

        asyncio.run(consume_one())
        self.assertTrue(streamer.closed)

    def test_answer_module_does_not_call_retrieve(self) -> None:
        from pathlib import Path

        source = Path(__file__).resolve().parents[2] / "src" / "voicerag" / "generation" / "answer.py"
        text = source.read_text(encoding="utf-8")
        self.assertNotIn("from voicerag.retrieval", text)
        self.assertNotIn("retrieve(", text)

    def test_answer_strips_urls_split_across_stream_chunks(self) -> None:
        streamer = FakeStreamer(["See https://", "zerodha.com/charges for fees."])
        chunks = asyncio.run(
            _collect(
                answer(
                    "zerodha",
                    "delivery brokerage",
                    _result(confident=True),
                    [],
                    config=_config(),
                    streamer=streamer,
                    tenant=load_tenant_config("zerodha"),
                )
            )
        )
        text = "".join(chunks)
        self.assertNotIn("https://", text)
        self.assertNotIn("zerodha.com", text)
        self.assertIn("fees", text)


if __name__ == "__main__":
    unittest.main()
