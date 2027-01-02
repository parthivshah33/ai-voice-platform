"""API tenant writes stay inside one validated YAML file."""
import unittest
from unittest.mock import patch

from pydantic import ValidationError

from tests.phase5_support import use_temp_config
from voicerag.core.config import add_tenant_source, create_tenant_config, load_tenant_config
from voicerag.core.errors import ConfigError, TenantExistsError, UnsafeUrlError
from voicerag.core.models import AddSourceRequest, CreateTenantRequest


def request(**changes) -> CreateTenantRequest:
    data = {
        "tenant_id": "acme",
        "display_name": "Acme Café",
        "site_url": "https://acme.example/",
        "policy_lines": ["Stay on topic."],
    }
    return CreateTenantRequest(**{**data, **changes})


class TenantWriteTests(unittest.TestCase):
    def setUp(self) -> None:
        self.config = use_temp_config(self)

    def test_create_writes_a_loadable_tenant_with_derived_hosts(self) -> None:
        create_tenant_config(request())
        tenant = load_tenant_config("acme")
        self.assertEqual(tenant.display_name, "Acme Café")
        self.assertEqual(tenant.seed_urls, ["https://acme.example/"])
        self.assertEqual(tenant.allow_hosts, ["acme.example", "www.acme.example"])
        self.assertTrue(tenant.collection_suffix)
        self.assertEqual(list((self.config / "tenants").glob("*.tmp")), [])

    def test_create_never_overwrites_an_existing_tenant(self) -> None:
        before = (self.config / "tenants" / "zerodha.yaml").read_bytes()
        with self.assertRaises(TenantExistsError):
            create_tenant_config(request(tenant_id="zerodha"))
        self.assertEqual((self.config / "tenants" / "zerodha.yaml").read_bytes(), before)

    def test_unsafe_or_reserved_tenant_ids_are_rejected(self) -> None:
        for tenant_id in ("Acme", "con", "lpt1", "a/b", "..", "a.b", "", "-a", "a\n"):
            with self.subTest(tenant_id=tenant_id), self.assertRaises(ValidationError):
                request(tenant_id=tenant_id)

    def test_unknown_fields_and_empty_policy_are_rejected(self) -> None:
        with self.assertRaises(ValidationError):
            request(collection_suffix="x")
        with self.assertRaises(ValidationError):
            request(policy_lines=[])
        with self.assertRaises(ValidationError):
            AddSourceRequest(url="https://acme.example/", tenant_id="zerodha")

    def test_unsafe_urls_write_nothing(self) -> None:
        for changes in ({"site_url": "http://127.0.0.1/"}, {"seed_urls": ["http://localhost/x"]}):
            with self.subTest(changes=changes), self.assertRaises(UnsafeUrlError):
                create_tenant_config(request(**changes))
        self.assertFalse((self.config / "tenants" / "acme.yaml").exists())

    def test_add_source_appends_the_seed_and_its_hosts_once(self) -> None:
        create_tenant_config(request())
        add_tenant_source("acme", AddSourceRequest(url="https://help.acme.example/docs"))
        add_tenant_source("acme", AddSourceRequest(url="https://help.acme.example/docs/"))
        tenant = load_tenant_config("acme")
        self.assertEqual(
            tenant.seed_urls, ["https://acme.example/", "https://help.acme.example/docs"]
        )
        self.assertIn("help.acme.example", tenant.allow_hosts)
        self.assertEqual(len(tenant.allow_hosts), len(set(tenant.allow_hosts)))

    def test_add_source_rejects_unsafe_urls_and_unknown_tenants(self) -> None:
        with self.assertRaises(UnsafeUrlError):
            add_tenant_source("zerodha", AddSourceRequest(url="http://169.254.169.254/"))
        with self.assertRaises(ConfigError):
            add_tenant_source("nobody", AddSourceRequest(url="https://acme.example/"))

    def test_a_failed_replace_leaves_no_partial_file(self) -> None:
        with patch("voicerag.core.config.os.replace", side_effect=OSError), self.assertRaises(OSError):
            create_tenant_config(request())
        self.assertFalse((self.config / "tenants" / "acme.yaml").exists())
        self.assertEqual(list((self.config / "tenants").glob("*.tmp")), [])
        self.assertTrue((self.config / "tenants" / "zerodha.yaml").exists())


if __name__ == "__main__":
    unittest.main()
