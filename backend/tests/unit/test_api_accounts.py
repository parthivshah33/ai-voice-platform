"""Signup, login, sessions, the access code and the accounts CLI."""
import io
import tempfile
import unittest
from contextlib import redirect_stdout
from datetime import timedelta
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from tests.phase5_api import ApiFixture, auth
from tests.phase5_support import use_temp_config
from voicerag.api.accounts import main as accounts_cli
from voicerag.core.config import load_tenant_config
from voicerag.core.passwords import hash_password, verify_password
from voicerag.infra import database as db

SIGNUP = {
    "company_name": "Gamma Labs",
    "website_url": "gamma.example",
    "email": "Owner@Gamma.example",
    "password": "correct horse battery",
}


class ErrorAsserts(unittest.TestCase):
    def assert_error(self, response, status: int, code: str) -> None:
        self.assertEqual((response.status_code, response.json()["error"]["code"]), (status, code), response.text)


class AccountTests(ErrorAsserts):
    def setUp(self) -> None:
        self.api = ApiFixture(self)
        self.client = self.api.client

    def signup(self, **changes):
        return self.client.post("/v1/auth/signup", json={**SIGNUP, **changes})

    def test_signup_creates_a_tenant_login_and_session(self) -> None:
        response = self.signup()
        self.assertEqual(response.status_code, 201, response.text)
        body = response.json()
        self.assertEqual(body["tenant_id"], "gamma-labs")
        tenant = load_tenant_config("gamma-labs")
        self.assertEqual(tenant.seed_urls, ["https://gamma.example"])
        self.assertEqual(tenant.policy_lines, ["Say you do not know."])
        me = self.client.get("/v1/me", headers=auth(body["token"])).json()
        self.assertEqual(
            (me["company_name"], me["email"], me["max_sources"], me["has_content"], me["latest_job"]),
            ("Gamma Labs", "owner@gamma.example", 3, False, None),
        )
        login = self.client.post(
            "/v1/auth/login", json={"email": "OWNER@gamma.example", "password": SIGNUP["password"]}
        )
        self.assertEqual(login.status_code, 200, login.text)

    def test_a_taken_name_gets_a_suffix_and_a_taken_email_is_refused(self) -> None:
        first = self.signup().json()["tenant_id"]
        second = self.signup(email="other@gamma.example").json()["tenant_id"]
        self.assertNotEqual(first, second)
        self.assertTrue(second.startswith("gamma-labs-"), second)
        self.assert_error(self.signup(), 409, "email_taken")

    def test_leftover_data_keeps_a_tenant_id_out_of_reach(self) -> None:
        # Vectors and keys survive a removed tenant file. A new business must not inherit them.
        (self.api.config_dir / "tenants" / "alpha.yaml").unlink()
        tenant_id = self.signup(company_name="Alpha").json()["tenant_id"]
        self.assertTrue(tenant_id.startswith("alpha-"), tenant_id)

    def test_a_failed_login_record_removes_the_new_tenant(self) -> None:
        with patch("voicerag.infra.database.create_user", side_effect=RuntimeError("disk full")):
            client = TestClient(self.api.app, raise_server_exceptions=False)
            self.assert_error(client.post("/v1/auth/signup", json=SIGNUP), 500, "internal_error")
        self.assertFalse((self.api.config_dir / "tenants" / "gamma-labs.yaml").exists())

    def test_bad_fields_and_unsafe_sites_create_nothing(self) -> None:
        self.assert_error(self.signup(password="short"), 422, "invalid_request")
        self.assert_error(self.signup(email="not-an-email"), 422, "invalid_request")
        self.assert_error(self.signup(company_name="   "), 422, "invalid_request")
        self.assert_error(self.signup(website_url="http://127.0.0.1/"), 422, "unsafe_url")
        self.assertFalse((self.api.config_dir / "tenants" / "gamma-labs.yaml").exists())

    def test_wrong_password_and_unknown_email_look_the_same(self) -> None:
        self.signup()
        answers = [
            self.client.post("/v1/auth/login", json={"email": email, "password": "wrong password"})
            for email in ("owner@gamma.example", "nobody@gamma.example")
        ]
        for response in answers:
            self.assert_error(response, 401, "invalid_login")
        self.assertEqual(answers[0].json(), answers[1].json())

    def test_logout_and_expiry_end_a_session(self) -> None:
        token = self.signup().json()["token"]
        self.assertEqual(self.client.post("/v1/auth/logout", headers=auth(token)).status_code, 204)
        self.assert_error(self.client.get("/v1/me", headers=auth(token)), 401, "unauthorized")
        user = db.find_user_by_tenant(self.api.engine, "gamma-labs")
        expired = db.create_session(self.api.engine, user.id, days=1).token
        later = db._now() + timedelta(days=2)
        with patch("voicerag.infra.database._now", return_value=later):
            self.assert_error(self.client.get("/v1/me", headers=auth(expired)), 401, "unauthorized")
        self.assertEqual(self.client.get("/v1/me", headers=auth(expired)).status_code, 200)

    def test_a_session_only_reaches_its_own_tenant(self) -> None:
        token = auth(self.signup().json()["token"])
        job = self.client.post("/v1/ingestions", json={"max_pages": 5}, headers=auth(self.api.keys["alpha"]))
        self.assert_error(
            self.client.get(f"/v1/ingestions/{job.json()['id']}", headers=token), 404, "job_not_found"
        )
        own = self.client.post("/v1/ingestions", json={"max_pages": 5}, headers=token)
        self.assertEqual(own.status_code, 202, own.text)
        stored = db.get_job(self.api.engine, "gamma-labs", own.json()["id"])
        self.assertEqual(stored.tenant_id, "gamma-labs")
        # Dashboard routes need a login, not an API key.
        self.assert_error(self.client.get("/v1/me", headers=auth(self.api.keys["alpha"])), 401, "unauthorized")

    def test_only_hashes_reach_the_database(self) -> None:
        token = self.signup().json()["token"]
        user, stored = db.find_login(self.api.engine, "owner@gamma.example")
        self.assertNotIn(SIGNUP["password"], stored)
        self.assertTrue(verify_password(SIGNUP["password"], stored))
        self.assertFalse(verify_password("another password", stored))
        self.assertFalse(verify_password(SIGNUP["password"], "garbage"))
        self.assertNotEqual(hash_password("same password"), hash_password("same password"))
        raw = Path(self.api.engine.url.database)
        content = b"".join(path.read_bytes() for path in raw.parent.glob(f"{raw.name}*"))
        self.assertNotIn(token.encode(), content)
        self.assertNotIn(SIGNUP["password"].encode(), content)


class AccessCodeTests(ErrorAsserts):
    def test_the_access_code_is_required_when_set(self) -> None:
        api = ApiFixture(self, signup_code="letmein")
        self.assertEqual(api.client.get("/v1/auth/options").json(), {"access_code_required": True})
        for code in (None, "wrong"):
            self.assert_error(
                api.client.post("/v1/auth/signup", json={**SIGNUP, "access_code": code}), 403, "access_code_invalid"
            )
        accepted = api.client.post("/v1/auth/signup", json={**SIGNUP, "access_code": "letmein"})
        self.assertEqual(accepted.status_code, 201, accepted.text)


class AttemptLimitTests(ErrorAsserts):
    def test_login_attempts_are_limited_per_client_address(self) -> None:
        api = ApiFixture(self, auth_attempts_per_minute=2)
        body = {"email": "a@b.example", "password": "whatever-long"}
        local = TestClient(api.app, client=("127.0.0.1", 5000))

        def attempt(address):
            return local.post("/v1/auth/login", json=body, headers={"X-Client-IP": address}).status_code

        self.assertEqual([attempt("203.0.113.1") for _ in range(3)], [401, 401, 429])
        self.assertEqual(attempt("203.0.113.2"), 401)
        # A remote caller cannot pick its own address to dodge the limit.
        remote = TestClient(api.app, client=("198.51.100.9", 5000))
        codes = [
            remote.post("/v1/auth/login", json=body, headers={"X-Client-IP": f"10.0.0.{n}"}).status_code
            for n in range(3)
        ]
        self.assertEqual(codes, [401, 401, 429])


class AccountsCliTests(unittest.TestCase):
    def setUp(self) -> None:
        use_temp_config(self)
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "app.db"
        self.engine = db.open_database(self.path)
        self.addCleanup(self.engine.dispose)

    def create(self, *passwords, tenant="zerodha", email="demo@zerodha.example"):
        with (
            patch("voicerag.infra.database.database_path", return_value=self.path),
            patch("voicerag.api.accounts.getpass", side_effect=passwords),
            redirect_stdout(io.StringIO()),
        ):
            accounts_cli(["create", "--tenant", tenant, "--email", email])

    def test_the_cli_gives_an_existing_tenant_one_login(self) -> None:
        self.create("long enough password", "long enough password")
        user, stored = db.find_login(self.engine, "demo@zerodha.example")
        self.assertEqual(user.tenant_id, "zerodha")
        self.assertTrue(verify_password("long enough password", stored))
        with self.assertRaises(SystemExit):
            self.create("long enough password", "long enough password", email="second@zerodha.example")

    def test_the_cli_rejects_weak_or_mismatched_passwords(self) -> None:
        for passwords in (("short", "short"), ("long enough password", "different password")):
            with self.subTest(passwords=passwords), self.assertRaises(SystemExit):
                self.create(*passwords)
        self.assertIsNone(db.find_login(self.engine, "demo@zerodha.example"))


if __name__ == "__main__":
    unittest.main()
