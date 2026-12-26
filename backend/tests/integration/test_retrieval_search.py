"""Live Qdrant tenant search. Skipped when Qdrant is not reachable."""
import unittest

import numpy as np
from qdrant_client import QdrantClient

from voicerag.core.config import qdrant_url
from voicerag.infra.vector_store import ensure_collection_exists, replace_tenant_chunks, search_tenant


COLLECTION = "chunks__retrieval_test"
DIM = 4


def _qdrant_or_skip() -> QdrantClient:
    client = QdrantClient(url=qdrant_url(), timeout=5)
    try:
        client.get_collections()
    except Exception as exc:  # pragma: no cover - depends on local Docker
        client.close()
        raise unittest.SkipTest(f"Qdrant is not reachable: {exc}") from exc
    return client


class LiveTenantSearchTests(unittest.TestCase):
    def setUp(self) -> None:
        self.client = _qdrant_or_skip()
        if self.client.collection_exists(COLLECTION):
            self.client.delete_collection(COLLECTION)
        ensure_collection_exists(self.client, COLLECTION, DIM)
        chunks = [
            {
                "chunk_id": "z1",
                "tenant_id": "zerodha",
                "source_type": "website",
                "url": "https://example.com/z",
                "title": "Z",
                "headings": {},
                "context": "",
                "text": "zerodha only",
                "tokens": 2,
                "chunk_index": 0,
            },
            {
                "chunk_id": "o1",
                "tenant_id": "other",
                "source_type": "website",
                "url": "https://example.com/o",
                "title": "O",
                "headings": {},
                "context": "",
                "text": "other tenant",
                "tokens": 2,
                "chunk_index": 0,
            },
        ]
        vectors = np.asarray([[1.0, 0.0, 0.0, 0.0], [1.0, 0.0, 0.0, 0.0]], dtype="float32")
        replace_tenant_chunks(self.client, COLLECTION, "zerodha", [chunks[0]], vectors[:1])
        replace_tenant_chunks(self.client, COLLECTION, "other", [chunks[1]], vectors[1:])

    def tearDown(self) -> None:
        if getattr(self, "client", None) is None:
            return
        if self.client.collection_exists(COLLECTION):
            self.client.delete_collection(COLLECTION)
        self.client.close()

    def test_search_returns_only_the_requested_tenant(self) -> None:
        hits = search_tenant(self.client, COLLECTION, "zerodha", [1.0, 0.0, 0.0, 0.0], top_k=5)
        tenants = {(hit.payload or {}).get("tenant_id") for hit in hits}
        self.assertEqual(tenants, {"zerodha"})


if __name__ == "__main__":
    unittest.main()
