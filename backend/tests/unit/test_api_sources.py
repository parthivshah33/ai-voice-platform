"""The 3-URL limit, replacing sources, the job list and job stages."""
import unittest
from unittest.mock import AsyncMock, patch

from tests.phase5_api import ApiFixture, auth
from voicerag.core.config import load_tenant_config
from voicerag.core.errors import NoContentError
from voicerag.infra import database as db
from voicerag.worker.jobs import run_next_job

THREE = ["https://alpha.example/", "https://docs.alpha.example/", "help.alpha.example"]


class SourceTests(unittest.TestCase):
    def setUp(self) -> None:
        self.api = ApiFixture(self)
        self.client = self.api.client
        self.alpha = auth(self.api.keys["alpha"])

    def put(self, urls):
        return self.client.put("/v1/sources", json={"urls": urls}, headers=self.alpha)

    def test_put_replaces_the_list_and_its_allowed_hosts(self) -> None:
        response = self.put(THREE)
        self.assertEqual(response.status_code, 200, response.text)
        tenant = load_tenant_config("alpha")
        self.assertEqual(tenant.seed_urls, [*THREE[:2], "https://help.alpha.example"])
        self.put(["https://docs.alpha.example/"])
        tenant = load_tenant_config("alpha")
        self.assertEqual(tenant.seed_urls, ["https://docs.alpha.example/"])
        self.assertEqual(tenant.allow_hosts, ["docs.alpha.example", "www.docs.alpha.example"])
        self.assertEqual(load_tenant_config("beta").seed_urls, ["https://beta.example/"])

    def test_an_unchanged_list_leaves_the_file_alone(self) -> None:
        path = self.api.config_dir / "tenants" / "alpha.yaml"
        path.write_text("# keep me\n" + path.read_text(encoding="utf-8"), encoding="utf-8")
        before = path.read_bytes()
        self.assertEqual(self.put(["https://alpha.example", "https://alpha.example/"]).status_code, 200)
        self.assertEqual(path.read_bytes(), before)

    def test_limits_and_unsafe_urls_are_refused(self) -> None:
        for urls, status, code in (
            ([*THREE, "https://blog.alpha.example/"], 422, "source_limit"),
            ([], 422, "invalid_request"),
            (["http://127.0.0.1/"], 422, "unsafe_url"),
        ):
            with self.subTest(urls=urls):
                response = self.put(urls)
                self.assertEqual((response.status_code, response.json()["error"]["code"]), (status, code))
        self.assertEqual(load_tenant_config("alpha").seed_urls, ["https://alpha.example/"])

    def test_adding_one_url_at_a_time_stops_at_the_limit(self) -> None:
        add = lambda url: self.client.post("/v1/sources", json={"url": url}, headers=self.alpha)
        self.assertEqual(add("https://docs.alpha.example/").status_code, 201)
        self.assertEqual(add("https://help.alpha.example/").status_code, 201)
        full = add("https://blog.alpha.example/")
        self.assertEqual((full.status_code, full.json()["error"]["code"]), (422, "source_limit"))
        self.assertEqual(add("https://help.alpha.example/").status_code, 201)

    def test_the_job_list_is_newest_first_and_private(self) -> None:
        ids = []
        for _ in range(6):
            job = db.create_job(self.api.engine, "alpha", 5)
            db.claim_next_job(self.api.engine)
            db.finish_job(self.api.engine, job.id, pages=1, chunks=1, points=1)
            ids.append(job.id)
        listed = self.client.get("/v1/ingestions", headers=self.alpha).json()
        self.assertEqual([job["id"] for job in listed], ids[:0:-1])
        self.assertEqual(self.client.get("/v1/ingestions", headers=auth(self.api.keys["beta"])).json(), [])


class JobStageTests(unittest.TestCase):
    def setUp(self) -> None:
        self.api = ApiFixture(self)
        self.engine = self.api.engine
        self.job = db.create_job(self.engine, "alpha", 5)
        self.seen = []

    def stage(self) -> str | None:
        return db.get_job(self.engine, "alpha", self.job.id).stage

    def test_a_job_reports_reading_then_indexing_then_no_stage(self) -> None:
        async def crawl(*_args, **_kwargs):
            self.seen.append(self.stage())
            return []

        def index(*_args, **_kwargs):
            self.seen.append(self.stage())
            raise NoContentError("Chunker produced no chunks")

        with (
            patch("voicerag.ingestion.pipeline.crawl_website", AsyncMock(side_effect=crawl)),
            patch("voicerag.ingestion.pipeline.ingest_pages", side_effect=index),
            patch("voicerag.ingestion.pipeline.write_jsonl"),
            patch("builtins.print"),
            self.assertLogs("voicerag.worker.jobs", level="ERROR"),
        ):
            failed = run_next_job(self.engine)
        self.assertEqual(self.seen, ["crawling", "indexing"])
        self.assertEqual((failed.status, failed.stage), ("failed", None))
        self.assertEqual(failed.error, "No readable text was found at those URLs.")


if __name__ == "__main__":
    unittest.main()
