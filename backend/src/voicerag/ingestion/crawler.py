"""Crawl a tenant website with Crawl4AI. Ported from notebooks/crawler.ipynb."""
from __future__ import annotations

from collections import Counter
from datetime import datetime, timezone
from urllib.parse import urlsplit

from crawl4ai import AsyncWebCrawler, CrawlerRunConfig
from crawl4ai.content_filter_strategy import PruningContentFilter
from crawl4ai.deep_crawling import BFSDeepCrawlStrategy
from crawl4ai.deep_crawling.filters import FilterChain, URLFilter
from crawl4ai.markdown_generation_strategy import DefaultMarkdownGenerator

from voicerag.core.config import IngestionConfig, TenantConfig
from voicerag.core.errors import UnsafeUrlError
from voicerag.ingestion.urls import is_crawlable_url, is_safe_url, normalize_url


def _host_and_path(url: str, tracking_params: set[str]) -> tuple[str, str]:
    parts = urlsplit(normalize_url(url, tracking_params))
    host = (parts.hostname or "").lower()
    if host.startswith("www."):
        host = host[4:]
    path = parts.path.rstrip("/") or "/"
    return host, path


def _path_under(path: str, seed_path: str) -> bool:
    if seed_path == "/":
        return True
    return path == seed_path or path.startswith(seed_path + "/")


def reserved_for_other_seed(
    url: str,
    current_seed: str,
    seed_urls: list[str],
    tracking_params: set[str],
) -> bool:
    """Return True when a more specific sibling seed owns this URL subtree."""
    url_host, url_path = _host_and_path(url, tracking_params)
    current_host, current_path = _host_and_path(current_seed, tracking_params)
    current_normalized = normalize_url(current_seed, tracking_params)
    for seed_url in seed_urls:
        if normalize_url(seed_url, tracking_params) == current_normalized:
            continue
        seed_host, seed_path = _host_and_path(seed_url, tracking_params)
        if seed_host != url_host or seed_path == "/":
            continue
        current_covers_seed = current_host == seed_host and _path_under(seed_path, current_path)
        if current_covers_seed and _path_under(url_path, seed_path):
            return True
    return False


class CrawlUrlFilter(URLFilter):
    """Keep HTML pages that belong to this seed and tenant host list."""

    def __init__(
        self,
        seed_url: str,
        seed_urls: list[str],
        config: IngestionConfig,
        allow_hosts: list[str] | None = None,
    ) -> None:
        super().__init__()
        self.seed_url = seed_url
        self.seed_urls = seed_urls
        self.config = config
        self.allow_hosts = {host.lower() for host in (allow_hosts or [])}
        self.tracking = set(config.tracking_params)

    def apply(self, url: str) -> bool:
        passed = is_crawlable_url(url, self.config)
        if passed and reserved_for_other_seed(url, self.seed_url, self.seed_urls, self.tracking):
            passed = False
        if passed and self.allow_hosts:
            host = (urlsplit(url).hostname or "").lower()
            passed = host in self.allow_hosts
        self._update_stats(passed)
        return passed


def make_crawl_config(
    seed_url: str,
    config: IngestionConfig,
    max_pages: int | None = None,
    seed_urls: list[str] | None = None,
    allow_hosts: list[str] | None = None,
) -> CrawlerRunConfig:
    """Build a generic Crawl4AI config with HTML and seed-scope filters."""
    seeds = seed_urls or [seed_url]
    filters = [CrawlUrlFilter(seed_url, seeds, config, allow_hosts=allow_hosts)]
    return CrawlerRunConfig(
        deep_crawl_strategy=BFSDeepCrawlStrategy(
            max_depth=config.max_depth,
            max_pages=max_pages or config.max_pages_per_seed,
            include_external=False,
            filter_chain=FilterChain(filters),
        ),
        excluded_tags=config.excluded_tags,
        exclude_external_links=config.exclude_external_links,
        markdown_generator=DefaultMarkdownGenerator(
            content_filter=PruningContentFilter(
                threshold=config.pruning_threshold,
                threshold_type=config.pruning_threshold_type,
                min_word_threshold=config.pruning_min_word_threshold,
            )
        ),
        verbose=True,
    )


def page_from_result(result, tracking_params: set[str]) -> dict:
    """Keep the crawl fields the chunker needs."""
    markdown = result.markdown
    metadata = result.metadata or {}
    final_url = getattr(result, "redirected_url", None) or result.url
    return {
        "url": normalize_url(final_url, tracking_params),
        "title": metadata.get("title") or "",
        "description": metadata.get("description") or "",
        "depth": metadata.get("depth", 0),
        "crawled_at": datetime.now(timezone.utc).isoformat(),
        "raw_markdown": markdown.raw_markdown if markdown is not None else "",
        "fit_markdown": (markdown.fit_markdown or "") if markdown is not None else "",
    }


def _page_has_content(page: dict) -> bool:
    return bool((page.get("raw_markdown") or "").strip() or (page.get("fit_markdown") or "").strip())


async def crawl_website(
    tenant: TenantConfig,
    config: IngestionConfig,
    max_pages_per_seed: int | None = None,
) -> list[dict]:
    """Crawl each tenant seed and return unique safe pages."""
    tracking = set(config.tracking_params)
    pages: dict[str, dict] = {}
    async with AsyncWebCrawler() as crawler:
        for index, seed_url in enumerate(tenant.seed_urls, start=1):
            if not is_safe_url(seed_url):
                raise UnsafeUrlError(f"Blocked unsafe seed URL: {seed_url}")
            print(f"\n[{index}/{len(tenant.seed_urls)}] Crawling {seed_url}")
            added = 0
            hosts: Counter[str] = Counter()
            results = await crawler.arun(
                url=seed_url,
                config=make_crawl_config(
                    seed_url,
                    config,
                    max_pages=max_pages_per_seed,
                    seed_urls=tenant.seed_urls,
                    allow_hosts=tenant.allow_hosts,
                ),
            )
            if not isinstance(results, list):
                results = [results]
            for result in results:
                if not result.success:
                    continue
                final_url = getattr(result, "redirected_url", None) or result.url
                if not is_safe_url(final_url) or not is_safe_url(result.url):
                    print(f"Skipped unsafe URL after fetch: {final_url}")
                    continue
                if not is_crawlable_url(final_url, config) or reserved_for_other_seed(
                    final_url, seed_url, tenant.seed_urls, tracking
                ):
                    continue
                page = page_from_result(result, tracking)
                host = urlsplit(page["url"]).hostname or ""
                if tenant.allow_hosts and host not in tenant.allow_hosts:
                    continue
                if not _page_has_content(page):
                    continue
                hosts[host] += 1
                if page["url"] in pages:
                    continue
                pages[page["url"]] = page
                added += 1
            print(f"Added {added} unique pages | successful pages by host: {dict(hosts)}")
    return list(pages.values())
