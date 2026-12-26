"""Local artifact purge for ingestion reruns."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from voicerag.ingestion.pipeline import purge_tenant_artifacts, tenant_output_dir


class PipelinePurgeTests(unittest.TestCase):
    def test_purge_removes_tenant_output_tree(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            tenant_dir = root / "data" / "acme"
            tenant_dir.mkdir(parents=True)
            (tenant_dir / "crawled_pages.jsonl").write_text("{}", encoding="utf-8")
            (root / "data" / "acme_small_crawl.jsonl").write_text("{}", encoding="utf-8")

            with patch("voicerag.ingestion.pipeline.repo_root", return_value=root):
                removed = purge_tenant_artifacts("acme")

            self.assertFalse(tenant_dir.exists())
            self.assertFalse((root / "data" / "acme_small_crawl.jsonl").exists())
            self.assertEqual(len(removed), 2)

    def test_tenant_output_dir_defaults_under_data(self) -> None:
        with patch("voicerag.ingestion.pipeline.repo_root", return_value=Path("/repo")):
            self.assertEqual(tenant_output_dir("acme"), Path("/repo/data/acme"))


if __name__ == "__main__":
    unittest.main()