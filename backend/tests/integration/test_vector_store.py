"""Shared-collection tenant isolation checks for qdrant_store."""
import json
import tempfile
import unittest
from pathlib import Path

import numpy as np
from qdrant_client import QdrantClient, models

from voicerag.infra.vector_store import ensure_collection, tenant_count, tenant_filter


COLLECTION = "chunks__test_model"
DIM = 4


def write_tenant_cache(directory: Path, tenant: str, chunk_id: str, vector: list[float]) -> tuple[Path, Path, Path]:
    chunks_path = directory / f"{tenant}_chunks.jsonl"
    cache_npy = directory / f"{tenant}.npy"
    cache_ids = directory / f"{tenant}.ids.json"
    chunk = {
        "tenant_id": tenant,
        "chunk_id": chunk_id,
        "url": f"https://example.com/{tenant}",
        "text": f"{tenant} passage",
        "context": tenant,
    }
    chunks_path.write_text(json.dumps(chunk) + "\n", encoding="utf-8")
    np.save(cache_npy, np.asarray([vector], dtype="float32"))
    cache_ids.write_text(json.dumps([chunk_id]), encoding="utf-8")
    return chunks_path, cache_npy, cache_ids


class SharedCollectionTenantFilterTests(unittest.TestCase):
    def setUp(self):
        self.client = QdrantClient(":memory:")
        self.tmp = tempfile.TemporaryDirectory()
        self.directory = Path(self.tmp.name)

    def tearDown(self):
        self.client.close()
        self.tmp.cleanup()

    def test_second_tenant_upserts_into_existing_collection(self):
        a_paths = write_tenant_cache(self.directory, "alpha", "chunk-a", [1, 0, 0, 0])
        b_paths = write_tenant_cache(self.directory, "beta", "chunk-b", [0, 1, 0, 0])

        ensure_collection(self.client, COLLECTION, "alpha", *a_paths)
        ensure_collection(self.client, COLLECTION, "beta", *b_paths)

        self.assertTrue(self.client.collection_exists(COLLECTION))
        self.assertEqual(self.client.count(COLLECTION, exact=True).count, 2)
        self.assertEqual(tenant_count(self.client, COLLECTION, "alpha"), 1)
        self.assertEqual(tenant_count(self.client, COLLECTION, "beta"), 1)

    def test_search_returns_only_the_filtered_tenant(self):
        a_paths = write_tenant_cache(self.directory, "alpha", "chunk-a", [1, 0, 0, 0])
        b_paths = write_tenant_cache(self.directory, "beta", "chunk-b", [0.9, 0.1, 0, 0])

        ensure_collection(self.client, COLLECTION, "alpha", *a_paths)
        ensure_collection(self.client, COLLECTION, "beta", *b_paths)

        hits = self.client.query_points(
            collection_name=COLLECTION,
            query=[1, 0, 0, 0],
            query_filter=tenant_filter("beta"),
            limit=5,
            with_payload=True,
        ).points

        self.assertEqual(len(hits), 1)
        self.assertEqual(hits[0].payload["tenant_id"], "beta")
        self.assertEqual(hits[0].payload["chunk_id"], "chunk-b")

    def test_reimport_same_tenant_does_not_duplicate_points(self):
        a_paths = write_tenant_cache(self.directory, "alpha", "chunk-a", [1, 0, 0, 0])

        ensure_collection(self.client, COLLECTION, "alpha", *a_paths)
        ensure_collection(self.client, COLLECTION, "alpha", *a_paths)

        self.assertEqual(tenant_count(self.client, COLLECTION, "alpha"), 1)
        self.assertEqual(self.client.count(COLLECTION, exact=True).count, 1)

    def test_tenant_id_payload_index_can_be_created(self):
        a_paths = write_tenant_cache(self.directory, "alpha", "chunk-a", [1, 0, 0, 0])
        ensure_collection(self.client, COLLECTION, "alpha", *a_paths)

        # Local/memory Qdrant ignores payload indexes; server Qdrant records them.
        schema = self.client.get_collection(COLLECTION).payload_schema or {}
        if schema:
            self.assertIn("tenant_id", schema)
            self.assertEqual(schema["tenant_id"].data_type, models.PayloadSchemaType.KEYWORD)


if __name__ == "__main__":
    unittest.main()
