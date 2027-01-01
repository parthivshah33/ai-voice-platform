"""Purging one tenant must not touch another tenant's data."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np
from qdrant_client import QdrantClient

from voicerag.infra.vector_store import replace_tenant_chunks, tenant_count
from voicerag.ingestion.__main__ import main
from voicerag.ingestion.pipeline import purge_tenant_artifacts, purge_tenant_vectors


def _chunk(tenant: str) -> dict:
    return {"tenant_id": tenant, "chunk_id": f"{tenant}-1", "text": tenant}


class TenantPurgeTests(unittest.TestCase):
    def test_vector_purge_keeps_other_tenants(self) -> None:
        client = QdrantClient(":memory:")
        for tenant in ("alpha", "beta"):
            replace_tenant_chunks(
                client, "chunks__test", tenant, [_chunk(tenant)], np.asarray([[1, 0]], dtype="float32")
            )
        with patch("voicerag.ingestion.pipeline.QdrantClient", return_value=client), patch.object(
            client, "close"
        ):
            self.assertEqual(purge_tenant_vectors("alpha", collection="chunks__test"), 1)
            self.assertEqual(purge_tenant_vectors("alpha", collection="chunks__test"), 0)
        self.assertEqual(tenant_count(client, "chunks__test", "alpha"), 0)
        self.assertEqual(tenant_count(client, "chunks__test", "beta"), 1)
        client.close()

    def test_artifact_purge_does_not_match_tenant_id_substrings(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            (root / "data").mkdir()
            other = root / "data" / "zerodha_small_crawl.jsonl"
            other.write_text("{}", encoding="utf-8")
            with patch("voicerag.ingestion.pipeline.repo_root", return_value=root):
                self.assertEqual(purge_tenant_artifacts("a"), [])
            self.assertTrue(other.exists())

    def test_cli_purge_only_deletes_the_selected_tenant(self) -> None:
        with (
            patch("voicerag.ingestion.__main__.purge_tenant_artifacts", return_value=[]),
            patch("voicerag.ingestion.__main__.purge_tenant_vectors", return_value=3) as vectors,
        ):
            main(["--tenant", "zerodha", "--purge-only"])
        vectors.assert_called_once_with("zerodha")


if __name__ == "__main__":
    unittest.main()
