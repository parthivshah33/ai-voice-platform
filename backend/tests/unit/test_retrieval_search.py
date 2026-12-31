"""Dense tenant search wiring."""
import os
import unittest
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from time import sleep
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np

from voicerag.core.config import RetrievalConfig
from voicerag.infra.embedder import _huggingface_embedder
from voicerag.infra.vector_store import search_tenant, tenant_filter
from voicerag.retrieval.retrieve import retrieve_sync
from voicerag.retrieval.search import chunk_context_text, scored_chunks_from_hits


class FakeQueryResult:
    def __init__(self, points):
        self.points = points


class FakeQdrant:
    def __init__(self, points):
        self.points = points
        self.calls = []

    def query_points(self, **kwargs):
        self.calls.append(kwargs)
        return FakeQueryResult(self.points)

    def close(self) -> None:
        return None


class FakeEmbedder:
    collection_name = "chunks__test"

    def __init__(self) -> None:
        self.queries: list[str] = []

    def embed_query(self, text: str):
        self.queries.append(text)
        return np.asarray([0.1, 0.2, 0.3], dtype="float32")


def _point(tenant: str, chunk_id: str, score: float, text: str):
    return SimpleNamespace(
        score=score,
        payload={
            "chunk_id": chunk_id,
            "tenant_id": tenant,
            "source_type": "website",
            "url": f"https://example.com/{chunk_id}",
            "title": chunk_id,
            "headings": {},
            "context": "Heading",
            "text": text,
            "tokens": 3,
            "chunk_index": 0,
        },
    )


class SearchTenantTests(unittest.TestCase):
    def test_search_passes_tenant_filter_and_top_k(self) -> None:
        client = FakeQdrant([_point("zerodha", "c1", 0.9, "alpha")])
        hits = search_tenant(client, "chunks__test", "zerodha", [0.1, 0.2], top_k=5)
        self.assertEqual(len(hits), 1)
        call = client.calls[0]
        self.assertEqual(call["limit"], 5)
        self.assertEqual(call["collection_name"], "chunks__test")
        self.assertEqual(call["query_filter"], tenant_filter("zerodha"))
        self.assertFalse(call["with_vectors"])
        self.assertIsNone(call["score_threshold"])


class RetrieveSyncTests(unittest.TestCase):
    def test_concurrent_first_queries_share_one_local_model(self) -> None:
        _huggingface_embedder.cache_clear()
        self.addCleanup(_huggingface_embedder.cache_clear)
        start = Barrier(2)
        embedder = FakeEmbedder()

        def load_model(config):
            sleep(0.1)  # Simulate a slow model load while the other query starts.
            return embedder

        def query(text):
            start.wait(timeout=5)
            return retrieve_sync("zerodha", text, client=FakeQdrant([]))

        with patch.dict(os.environ, {"EMBEDDING_PROVIDER": "huggingface"}):
            with patch("voicerag.infra.embedder.HuggingFaceEmbedder", side_effect=load_model) as constructor:
                with ThreadPoolExecutor(max_workers=2) as pool:
                    list(pool.map(query, ["brokerage", "fees"]))
                retrieve_sync("zerodha", "delivery", client=FakeQdrant([]))

        constructor.assert_called_once()
        self.assertCountEqual(embedder.queries, ["brokerage", "fees", "delivery"])

    def test_retrieve_uses_embed_query_and_yaml_top_k(self) -> None:
        client = FakeQdrant(
            [
                _point("zerodha", "c1", 0.88, "brokerage"),
                _point("other", "c2", 0.10, "should not matter to fake"),
            ]
        )
        embedder = FakeEmbedder()
        config = RetrievalConfig(
            top_k=2,
            fetch_k=2,
            mmr_enabled=False,
            mmr_lambda=0.6,
            reranker_enabled=False,
            reranker_model_id="",
            confidence_threshold=None,
        )
        result = retrieve_sync(
            "zerodha",
            "delivery brokerage",
            config=config,
            embedder=embedder,
            client=client,
            collection="chunks__test",
        )
        self.assertEqual(embedder.queries, ["delivery brokerage"])
        self.assertEqual(client.calls[0]["limit"], 2)
        self.assertEqual(client.calls[0]["query_filter"], tenant_filter("zerodha"))
        self.assertEqual(len(result.chunks), 2)
        self.assertTrue(result.is_confident)
        self.assertIn("brokerage", chunk_context_text(result.chunks[0].chunk))

    def test_retrieve_marks_unconfident_when_top_score_is_below_threshold(self) -> None:
        client = FakeQdrant([_point("zerodha", "c1", 0.40, "weak")])
        config = RetrievalConfig(
            top_k=1,
            fetch_k=1,
            mmr_enabled=False,
            mmr_lambda=0.6,
            reranker_enabled=False,
            reranker_model_id="",
            confidence_threshold=0.75,
        )
        result = retrieve_sync(
            "zerodha",
            "unknown",
            config=config,
            embedder=FakeEmbedder(),
            client=client,
            collection="chunks__test",
        )
        self.assertFalse(result.is_confident)
        self.assertEqual(len(result.chunks), 1)


class PayloadMappingTests(unittest.TestCase):
    def test_scored_chunks_keep_payload_text_and_score(self) -> None:
        scored = scored_chunks_from_hits([_point("zerodha", "c9", 0.55, "hello")])
        self.assertEqual(scored[0].chunk.chunk_id, "c9")
        self.assertEqual(scored[0].score, 0.55)


if __name__ == "__main__":
    unittest.main()
