"""Tenant replace keeps isolation and a stable point count."""
import unittest

import numpy as np
from qdrant_client import QdrantClient

from voicerag.infra.vector_store import replace_tenant_chunks, tenant_count, tenant_filter


def _chunk(tenant: str, chunk_id: str, text: str) -> dict:
    return {
        "tenant_id": tenant,
        "chunk_id": chunk_id,
        "url": f"https://example.com/{tenant}",
        "text": text,
        "context": tenant,
        "title": tenant,
        "headings": {},
        "source_type": "website",
        "tokens": 4,
        "chunk_index": 0,
    }


class TenantReplaceTests(unittest.TestCase):
    def setUp(self) -> None:
        self.client = QdrantClient(":memory:")

    def tearDown(self) -> None:
        self.client.close()

    def test_search_returns_only_the_filtered_tenant_after_replace(self) -> None:
        replace_tenant_chunks(
            self.client,
            "chunks__test",
            "alpha",
            [_chunk("alpha", "a1", "alpha passage")],
            np.asarray([[1, 0, 0, 0]], dtype="float32"),
        )
        replace_tenant_chunks(
            self.client,
            "chunks__test",
            "beta",
            [_chunk("beta", "b1", "beta passage")],
            np.asarray([[0, 1, 0, 0]], dtype="float32"),
        )
        hits = self.client.query_points(
            collection_name="chunks__test",
            query=[1, 0, 0, 0],
            query_filter=tenant_filter("beta"),
            limit=5,
            with_payload=True,
        ).points
        self.assertEqual(len(hits), 1)
        self.assertEqual(hits[0].payload["tenant_id"], "beta")

    def test_second_replace_keeps_the_same_point_count_and_drops_stale_ids(self) -> None:
        first = [
            _chunk("alpha", "keep", "keep passage"),
            _chunk("alpha", "drop", "drop passage"),
        ]
        replace_tenant_chunks(
            self.client,
            "chunks__test",
            "alpha",
            first,
            np.asarray([[1, 0, 0, 0], [0, 1, 0, 0]], dtype="float32"),
        )
        replace_tenant_chunks(
            self.client,
            "chunks__test",
            "alpha",
            [_chunk("alpha", "keep", "keep passage")],
            np.asarray([[1, 0, 0, 0]], dtype="float32"),
        )
        self.assertEqual(tenant_count(self.client, "chunks__test", "alpha"), 1)
        replace_tenant_chunks(
            self.client,
            "chunks__test",
            "alpha",
            [_chunk("alpha", "keep", "keep passage")],
            np.asarray([[1, 0, 0, 0]], dtype="float32"),
        )
        self.assertEqual(tenant_count(self.client, "chunks__test", "alpha"), 1)


if __name__ == "__main__":
    unittest.main()
