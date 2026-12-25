"""Crawl a tenant website with Crawl4AI. Ported from notebooks/crawler.ipynb."""
from __future__ import annotations

from collections import Counter
from datetime import datetime, timezone
from urllib.parse import urlsplit

from crawl4ai import AsyncWebCrawler, CrawlerRunConfig
from crawl4ai.content_filter_strategy import PruningContentFilter
from crawl4ai.deep_crawling import BFSDeepCrawlStrategy
from crawl4ai.deep_crawling.filters import FilterChain, URLPatternFilter
from crawl4ai.markdown_generation_strategy import DefaultMarkdownGenerator

from voicerag.core.config import IngestionConfig, TenantConfig
from voicerag.core.errors import UnsafeUrlError
from voicerag.ingestion.urls import is_safe_url, normalize_url


def make_crawl_config(seed_url: str, config: IngestionConfig, max_pages: int | None = None) -> CrawlerRunConfig:
    """Build the Crawl4AI config used by the notebook, with optional page cap."""
    filters = []
    tracking = set(config.tracking_params)
    if normalize_url(seed_url, tracking) == "https://zerodha.com/":
        filters.append(
            URLPatternFilter(
                patterns=r"^https?://(?:www\.)?zerodha\.com/varsity(?:[/?#]|$)",
                reverse=True,
            )
        )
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
                config=make_crawl_config(seed_url, config, max_pages=max_pages_per_seed),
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
                page = page_from_result(result, tracking)
                host = urlsplit(page["url"]).hostname or ""
                if tenant.allow_hosts and host not in tenant.allow_hosts:
                    continue
                hosts[host] += 1
                if page["url"] in pages:
                    continue
                pages[page["url"]] = page
                added += 1
            print(f"Added {added} unique pages | successful pages by host: {dict(hosts)}")
    return list(pages.values())
