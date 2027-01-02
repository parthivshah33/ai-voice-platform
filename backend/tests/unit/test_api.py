"""Auth, tenant isolation, errors and limits for the HTTP routes."""
import unittest
from pathlib import Path

from tests.phase5_api import ADMIN, ApiFixture, auth
from voicerag.core.config import load_tenant_config
from voicerag.infra import database as db

NEW_TENANT = {
    "tenant_id": "gamma",
    "display_name": "Gamma",
    "site_url": "https://gamma.example/",
    "policy_lines": ["Stay on topic."],
}


class ApiTests(unittest.TestCase):
    def setUp(self) -> None:
        self.api = ApiFixture(self)
        self.client = self.api.client
        self.alpha, self.beta = auth(self.api.keys["alpha"]), auth(self.api.keys["beta"])

    def assert_error(self, response, status: int, code: str) -> None:
        self.assertEqual((response.status_code, response.json()["error"]["code"]), (status, code), response.text)

    def test_health_needs_no_key_and_reports_a_lost_qdrant(self) -> None:
        self.assertEqual(self.client.get("/v1/health").json(), {"status": "ok", "database": True, "qdrant": True})
        self.api.app.state.services.client = None
        response = self.client.get("/v1/health")
        self.assertEqual((response.status_code, response.json()["qdrant"]), (503, False))

    def test_missing_wrong_and_revoked_keys_are_rejected(self) -> None:
        for headers in ({}, auth("vr_wrong")):
            self.assert_error(self.client.get("/v1/ingestions/x", headers=headers), 401, "unauthorized")
        record = db.verify_api_key(self.api.engine, self.api.keys["alpha"])
        db.revoke_api_key(self.api.engine, record.id)
        self.assert_error(self.client.get("/v1/ingestions/x", headers=self.alpha), 401, "unauthorized")

    def test_only_the_admin_key_creates_tenants(self) -> None:
        for headers in ({}, self.alpha):
            response = self.client.post("/v1/tenants", json=NEW_TENANT, headers=headers)
            self.assert_error(response, 401, "unauthorized")
        created = self.client.post("/v1/tenants", json=NEW_TENANT, headers=auth(ADMIN))
        self.assertEqual(created.status_code, 201, created.text)
        self.assertEqual(load_tenant_config("gamma").display_name, "Gamma")
        key = auth(created.json()["api_key"])
        self.assertEqual(self.client.post("/v1/ingestions", headers=key).status_code, 202)
        again = self.client.post("/v1/tenants", json=NEW_TENANT, headers=auth(ADMIN))
        self.assert_error(again, 409, "tenant_exists")
        self.assert_error(self.client.post("/v1/tenants", json=NEW_TENANT, headers=key), 401, "unauthorized")

    def test_unsafe_urls_and_body_tenant_ids_are_rejected(self) -> None:
        unsafe = {**NEW_TENANT, "site_url": "http://127.0.0.1/"}
        self.assert_error(self.client.post("/v1/tenants", json=unsafe, headers=auth(ADMIN)), 422, "unsafe_url")
        response = self.client.post("/v1/sources", json={"url": "http://localhost/"}, headers=self.alpha)
        self.assert_error(response, 422, "unsafe_url")
        for path, body in (
            ("/v1/sources", {"url": "https://alpha.example/docs", "tenant_id": "beta"}),
            ("/v1/ingestions", {"tenant_id": "beta"}),
            ("/v1/chat", {"message": "hello", "tenant_id": "beta"}),
        ):
            with self.subTest(path=path):
                self.assert_error(self.client.post(path, json=body, headers=self.alpha), 422, "invalid_request")

    def test_a_source_is_added_only_to_the_callers_tenant(self) -> None:
        response = self.client.post("/v1/sources", json={"url": "https://docs.alpha.example/"}, headers=self.alpha)
        self.assertEqual(response.status_code, 201, response.text)
        self.assertIn("docs.alpha.example", response.json()["allow_hosts"])
        self.assertEqual(load_tenant_config("beta").seed_urls, ["https://beta.example/"])

    def test_jobs_are_private_and_limited_to_one_active(self) -> None:
        accepted = self.client.post("/v1/ingestions", json={"max_pages": 5}, headers=self.alpha)
        self.assertEqual((accepted.status_code, accepted.json()["status"]), (202, "queued"))
        job = f"/v1/ingestions/{accepted.json()['id']}"
        self.assertEqual(self.client.get(job, headers=self.alpha).json()["max_pages"], 5)
        self.assert_error(self.client.get(job, headers=self.beta), 404, "job_not_found")
        self.assert_error(self.client.post("/v1/ingestions", headers=self.alpha), 409, "job_active")
        too_many = self.client.post("/v1/ingestions", json={"max_pages": 100000}, headers=self.beta)
        self.assert_error(too_many, 422, "invalid_request")

    def test_the_api_description_can_be_generated(self) -> None:
        paths = self.client.get("/openapi.json").json()["paths"]
        self.assertIn("/v1/chat", paths)
        self.assertIn("/v1/widget/{tenant_id}/voice/offer", paths)

    def test_framework_errors_use_the_same_shape(self) -> None:
        self.assert_error(self.client.get("/v1/nothing"), 404, "not_found")
        self.assert_error(self.client.delete("/v1/health"), 405, "method_not_allowed")


class RateLimitTests(unittest.TestCase):
    def test_each_key_has_its_own_request_limit(self) -> None:
        api = ApiFixture(self, requests_per_minute=2)
        alpha, beta = auth(api.keys["alpha"]), auth(api.keys["beta"])
        codes = [api.client.get("/v1/ingestions/x", headers=alpha).status_code for _ in range(3)]
        self.assertEqual(codes, [404, 404, 429])
        self.assertEqual(api.client.get("/v1/ingestions/x", headers=beta).status_code, 404)


class ModelRuleTests(unittest.TestCase):
    def test_phase_5_modules_use_no_dataclasses(self) -> None:
        source = Path(__file__).resolve().parents[2] / "src" / "voicerag"
        files = [*source.glob("api/**/*.py"), *source.glob("worker/*.py"), source / "infra" / "database.py"]
        self.assertGreater(len(files), 10)
        for path in files:
            text = path.read_text(encoding="utf-8")
            for banned in ("@dataclass", "import dataclass", "from dataclasses", "NamedTuple", "TypedDict"):
                self.assertNotIn(banned, text, path.name)


if __name__ == "__main__":
    unittest.main()
