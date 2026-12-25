"""Unsafe URL blocking for the crawler."""
import unittest

from voicerag.ingestion.urls import is_safe_url, normalize_url


class UrlSafetyTests(unittest.TestCase):
    def test_normalize_strips_tracking_and_trailing_slash(self) -> None:
        self.assertEqual(
            normalize_url("https://zerodha.com/charges/?utm_source=test#fees"),
            "https://zerodha.com/charges",
        )
        self.assertEqual(
            normalize_url("https://support.zerodha.com/?page=2"),
            "https://support.zerodha.com/?page=2",
        )

    def test_blocks_localhost_private_link_local_and_metadata(self) -> None:
        blocked = [
            "http://localhost/admin",
            "http://127.0.0.1/",
            "http://192.168.1.10/status",
            "http://10.0.0.8/",
            "http://172.16.0.4/",
            "http://169.254.1.1/",
            "http://169.254.169.254/latest/meta-data/",
            "http://[::1]/",
        ]
        for url in blocked:
            with self.subTest(url=url):
                self.assertFalse(is_safe_url(url))

    def test_allows_public_https_tenant_url(self) -> None:
        self.assertTrue(is_safe_url("https://zerodha.com/"))
        self.assertTrue(is_safe_url("https://support.zerodha.com/"))


if __name__ == "__main__":
    unittest.main()
