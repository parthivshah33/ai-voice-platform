"""Queued jobs run through the real ingestion pipeline with fake crawl, model and index."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, patch

import numpy as np
from qdrant_client import QdrantClient

from tests.phase5_support import use_temp_config
from voicerag.core.config import load_embedding_config
from voicerag.infra import database as db
from voicerag.infra.vector_store import tenant_count
from voicerag.worker.__main__ import main as worker_cli
from voicerag.worker.jobs import run_next_job


class _Embedder:
    def embed_documents(self, texts):
        return np.ones((len(texts), 4), dtype="float32")


def _page() -> dict:
    body = "Acme sells anvils to careful customers. Delivery takes three working days. " * 20
    return {"url": "https://acme.example/", "title": "Acme", "raw_markdown": f"# Delivery\n\n{body}"}


class WorkerTests(unittest.TestCase):
    def setUp(self) -> None:
        use_temp_config(self)
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.engine = db.open_database(self.root / "app.db")
        self.addCleanup(self.engine.dispose)
        self.client = QdrantClient(":memory:")
        self.addCleanup(self.client.close)
        self.crawl = AsyncMock(return_value=[_page()])
        for patcher in (
            patch("voicerag.ingestion.pipeline.repo_root", return_value=self.root),
            patch("voicerag.ingestion.pipeline.crawl_website", self.crawl),
            patch("voicerag.ingestion.pipeline.get_embedder", return_value=_Embedder()),
            patch("voicerag.ingestion.pipeline.QdrantClient", return_value=self.client),
            patch.object(self.client, "close"),
        ):
            patcher.start()
            self.addCleanup(patcher.stop)

    def test_a_job_goes_from_queued_to_succeeded_in_its_own_folder(self) -> None:
        self.assertIsNone(run_next_job(self.engine))
        job = db.create_job(self.engine, "zerodha", 5)
        done = run_next_job(self.engine)
        self.assertEqual((done.status, done.pages, done.error), ("succeeded", 1, None))
        self.assertEqual(done.points, done.chunks)
        collection = load_embedding_config().collection_name
        self.assertEqual(tenant_count(self.client, collection, "zerodha"), done.points)
        job_dir = self.root / "data" / "zerodha" / "jobs" / job.id
        self.assertTrue((job_dir / "crawled_pages.jsonl").exists())
        self.assertTrue((job_dir / "chunks.jsonl").exists())
        self.assertFalse((self.root / "data" / "zerodha" / "crawled_pages.jsonl").exists())
        self.assertEqual(self.crawl.await_args.kwargs["max_pages_per_seed"], 5)

    def test_a_failing_job_records_a_safe_error(self) -> None:
        self.crawl.side_effect = RuntimeError("secret token at C:/private")
        db.create_job(self.engine, "zerodha", None)
        with self.assertLogs("voicerag.worker.jobs", level="ERROR"):
            failed = run_next_job(self.engine)
        self.assertEqual(failed.status, "failed")
        self.assertIn("RuntimeError", failed.error)
        self.assertNotIn("secret", failed.error)

    def test_startup_fails_jobs_a_stopped_worker_left_running(self) -> None:
        job = db.create_job(self.engine, "zerodha", None)
        db.claim_next_job(self.engine)
        with patch("voicerag.infra.database.database_path", return_value=self.root / "app.db"):
            worker_cli(["--once"])
        left = db.get_job(self.engine, "zerodha", job.id)
        self.assertEqual(left.status, "failed")
        self.crawl.assert_not_awaited()


if __name__ == "__main__":
    unittest.main()
