"""Generic crawler URL rules. No tenant-specific branches."""
import inspect
import unittest

from voicerag.core.config import load_ingestion_config
from voicerag.ingestion import crawler
from voicerag.ingestion.crawler import make_crawl_config, reserved_for_other_seed
from voicerag.ingestion.urls import is_crawlable_url


class CrawlerGenericityTests(unittest.TestCase):
    def setUp(self) -> None:
        self.config = load_ingestion_config()

    def test_crawler_module_has_no_tenant_specific_conditions(self) -> None:
        source = inspect.getsource(crawler).lower()
        self.assertNotIn("zerodha", source)
        self.assertNotIn("varsity", source)

    def test_html_pages_are_crawlable(self) -> None:
        self.assertTrue(is_crawlable_url("https://example.com/help/fees", self.config))
        self.assertTrue(is_crawlable_url("https://example.com/app.php", self.config))
        self.assertTrue(is_crawlable_url("https://example.com/docs/guide.aspx", self.config))

    def test_non_html_downloads_are_not_crawlable(self) -> None:
        blocked = [
            "https://example.com/brochure.pdf",
            "https://example.com/logo.png",
            "https://example.com/archive.zip",
            "https://example.com/prices.xlsx",
        ]
        for url in blocked:
            with self.subTest(url=url):
                self.assertFalse(is_crawlable_url(url, self.config))

    def test_auth_cart_admin_and_feed_urls_are_not_crawlable(self) -> None:
        blocked = [
            "https://example.com/login",
            "https://example.com/account/signin",
            "https://example.com/cart",
            "https://example.com/checkout",
            "https://example.com/wp-admin/",
            "https://example.com/feed",
            "https://example.com/blog/?replytocom=12",
        ]
        for url in blocked:
            with self.subTest(url=url):
                self.assertFalse(is_crawlable_url(url, self.config))

    def test_broader_seed_leaves_a_more_specific_seed_subtree_alone(self) -> None:
        seeds = ["https://example.com/", "https://example.com/docs/", "https://help.example.com/"]
        tracking = set(self.config.tracking_params)
        self.assertTrue(
            reserved_for_other_seed(
                "https://example.com/docs/intro",
                "https://example.com/",
                seeds,
                tracking,
            )
        )
        self.assertFalse(
            reserved_for_other_seed(
                "https://example.com/pricing",
                "https://example.com/",
                seeds,
                tracking,
            )
        )
        self.assertFalse(
            reserved_for_other_seed(
                "https://example.com/docs/intro",
                "https://example.com/docs/",
                seeds,
                tracking,
            )
        )

    def test_crawl_config_uses_generic_filters_for_any_homepage_seed(self) -> None:
        crawl_config = make_crawl_config(
            "https://example.com/",
            self.config,
            seed_urls=["https://example.com/", "https://example.com/docs/"],
        )
        filters = crawl_config.deep_crawl_strategy.filter_chain.filters
        self.assertTrue(filters)
        rejected = []
        accepted = []
        for url in (
            "https://example.com/pricing",
            "https://example.com/docs/intro",
            "https://example.com/login",
            "https://example.com/file.pdf",
        ):
            if all(item.apply(url) for item in filters):
                accepted.append(url)
            else:
                rejected.append(url)
        self.assertEqual(accepted, ["https://example.com/pricing"])
        self.assertEqual(
            rejected,
            [
                "https://example.com/docs/intro",
                "https://example.com/login",
                "https://example.com/file.pdf",
            ],
        )


if __name__ == "__main__":
    unittest.main()
