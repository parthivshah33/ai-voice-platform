"""Confidence gate behaviour."""
import unittest

from voicerag.core.models import Chunk, ScoredChunk
from voicerag.retrieval.confidence import is_retrieval_confident


def _scored(score: float) -> ScoredChunk:
    chunk = Chunk(
        chunk_id="c1",
        tenant_id="zerodha",
        source_type="website",
        url="https://example.com",
        title="Title",
        context="",
        text="passage",
        tokens=1,
        chunk_index=0,
    )
    return ScoredChunk(chunk=chunk, score=score)


class ConfidenceGateTests(unittest.TestCase):
    def test_empty_hits_are_never_confident(self) -> None:
        self.assertFalse(is_retrieval_confident([], None))
        self.assertFalse(is_retrieval_confident([], 0.5))

    def test_null_threshold_is_confident_when_any_chunk_exists(self) -> None:
        self.assertTrue(is_retrieval_confident([_scored(0.11)], None))

    def test_numeric_threshold_uses_the_top_score(self) -> None:
        chunks = [_scored(0.72), _scored(0.91)]
        self.assertTrue(is_retrieval_confident(chunks, 0.70))
        self.assertFalse(is_retrieval_confident(chunks, 0.80))


if __name__ == "__main__":
    unittest.main()
