"""Keys and jobs live in SQLite and leave it as Pydantic records."""
import hashlib
import io
import sqlite3
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from pydantic import BaseModel

from tests.phase5_support import use_temp_config
from voicerag.api.keys import main as keys_cli
from voicerag.core.errors import ActiveJobError, ConfigError
from voicerag.infra import database as db


class DatabaseTests(unittest.TestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "app.db"
        self.engine = db.open_database(self.path)
        self.addCleanup(self.engine.dispose)

    def test_only_the_key_hash_is_stored_and_revoked_keys_stop_working(self) -> None:
        created = db.create_api_key(self.engine, "alpha")
        self.assertIsInstance(created, BaseModel)
        record = db.verify_api_key(self.engine, created.key)
        self.assertEqual(record.tenant_id, "alpha")
        self.assertFalse(hasattr(record, "key"))
        self.assertIsNone(db.verify_api_key(self.engine, "wrong"))
        connection = sqlite3.connect(self.path)
        row = connection.execute("SELECT * FROM api_keys").fetchone()
        connection.close()
        self.assertNotIn(created.key, row)
        self.assertIn(hashlib.sha256(created.key.encode()).hexdigest(), row)
        self.assertIsNotNone(db.revoke_api_key(self.engine, created.id).revoked_at)
        self.assertIsNone(db.verify_api_key(self.engine, created.key))
        self.assertIsNone(db.revoke_api_key(self.engine, "missing"))

    def test_one_active_job_per_tenant_and_tenant_scoped_reads(self) -> None:
        job = db.create_job(self.engine, "alpha", 5)
        self.assertEqual((job.status, job.max_pages), ("queued", 5))
        with self.assertRaises(ActiveJobError):
            db.create_job(self.engine, "alpha", None)
        db.create_job(self.engine, "beta", None)
        self.assertEqual(db.get_job(self.engine, "alpha", job.id).id, job.id)
        self.assertIsNone(db.get_job(self.engine, "beta", job.id))

    def test_jobs_are_claimed_oldest_first_and_only_once(self) -> None:
        first = db.create_job(self.engine, "alpha", None)
        second = db.create_job(self.engine, "beta", None)
        claimed = db.claim_next_job(self.engine)
        self.assertEqual((claimed.id, claimed.status), (first.id, "running"))
        self.assertIsNotNone(claimed.started_at.tzinfo)
        self.assertEqual(db.claim_next_job(self.engine).id, second.id)
        self.assertIsNone(db.claim_next_job(self.engine))
        with self.assertRaises(ActiveJobError):
            db.create_job(self.engine, "alpha", None)

    def test_finished_and_interrupted_jobs_free_the_tenant(self) -> None:
        db.create_job(self.engine, "alpha", None)
        job = db.claim_next_job(self.engine)
        done = db.finish_job(self.engine, job.id, pages=2, chunks=3, points=3)
        self.assertEqual((done.status, done.pages, done.chunks, done.points), ("succeeded", 2, 3, 3))
        db.create_job(self.engine, "alpha", None)
        db.claim_next_job(self.engine)
        self.assertEqual(db.fail_running_jobs(self.engine, "Worker stopped"), 1)
        again = db.create_job(self.engine, "alpha", None)
        failed = db.fail_job(self.engine, again.id, "boom")
        self.assertEqual((failed.status, failed.error), ("failed", "boom"))

    def test_keys_cli_creates_and_revokes_a_key_for_a_known_tenant(self) -> None:
        use_temp_config(self)
        output = io.StringIO()
        with patch("voicerag.infra.database.database_path", return_value=self.path), redirect_stdout(output):
            keys_cli(["create", "--tenant", "zerodha"])
            values = dict(line.split(": ", 1) for line in output.getvalue().splitlines() if ": " in line)
            self.assertEqual(db.verify_api_key(self.engine, values["key"]).tenant_id, "zerodha")
            keys_cli(["revoke", "--key-id", values["id"]])
            self.assertIsNone(db.verify_api_key(self.engine, values["key"]))
            with self.assertRaises(ConfigError):
                keys_cli(["create", "--tenant", "nobody"])


if __name__ == "__main__":
    unittest.main()
