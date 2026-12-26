"""Shared retrieval result contracts."""
import unittest

from voicerag.core.models import Chunk, RetrievalResult, ScoredChunk


class RetrievalModelTests(unittest.TestCase):
    def test_retrieval_result_keeps_query_chunks_and_confidence(self) -> None:
        chunk = Chunk(
            chunk_id="c1",
            tenant_id="zerodha",
            source_type="website",
            url="https://zerodha.com/charges",
            title="Charges",
            headings={},
            context="Charges",
            text="Equity delivery is free.",
            tokens=4,
            chunk_index=0,
        )
        result = RetrievalResult(
            query="delivery brokerage",
            chunks=[ScoredChunk(chunk=chunk, score=0.81)],
            is_confident=True,
        )
        self.assertEqual(result.chunks[0].score, 0.81)
        self.assertTrue(result.is_confident)


if __name__ == "__main__":
    unittest.main()
