"""reply() retrieves, then answers."""
import asyncio
import unittest
from collections.abc import AsyncIterator

from voicerag.core.models import Chunk, RetrievalResult, ScoredChunk
from voicerag.generation.reply import reply


class FakeStreamer:
    async def stream(self, messages: list[dict[str, str]]) -> AsyncIterator[str]:
        yield "Equity delivery is free."


def _result() -> RetrievalResult:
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
        is_confident=True,
    )


class ReplyTests(unittest.TestCase):
    def test_reply_calls_retrieve_then_answer(self) -> None:
        calls: list[str] = []

        async def fake_retrieve(tenant_id, query, **kwargs):
            calls.append(f"retrieve:{tenant_id}:{query}")
            return _result()

        async def run() -> str:
            result, tokens = await reply(
                "zerodha",
                "delivery brokerage",
                [],
                retrieve_fn=fake_retrieve,
                streamer=FakeStreamer(),
            )
            text = "".join([chunk async for chunk in tokens])
            self.assertTrue(result.is_confident)
            return text

        text = asyncio.run(run())
        self.assertEqual(calls, ["retrieve:zerodha:delivery brokerage"])
        self.assertEqual(text, "Equity delivery is free.")


if __name__ == "__main__":
    unittest.main()
