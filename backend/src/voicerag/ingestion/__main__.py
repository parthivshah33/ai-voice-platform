"""CLI: python -m voicerag.ingestion --tenant zerodha --from-crawl <path> --variant <name>."""
from __future__ import annotations

import argparse
import asyncio
from pathlib import Path

from voicerag.core.config import load_embedding_config, load_ingestion_config, load_tenant_config
from voicerag.core.paths import repo_root
from voicerag.ingestion.crawler import crawl_website
from voicerag.ingestion.pipeline import ingest_pages, load_pages, write_jsonl


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Ingest a tenant website into Qdrant.")
    parser.add_argument("--tenant", required=True, help="Tenant id, for example zerodha")
    parser.add_argument("--from-crawl", dest="from_crawl", help="Existing crawl JSONL path")
    parser.add_argument("--variant", default="raw_markdown", help="Markdown field to chunk")
    parser.add_argument("--crawl", action="store_true", help="Crawl the tenant site into data/")
    parser.add_argument("--max-pages", type=int, default=None, help="Optional crawl page cap per seed")
    parser.add_argument("--output-dir", default=None, help="Directory for new crawl/chunk/cache outputs")
    return parser


def main(argv: list[str] | None = None) -> None:
    args = build_parser().parse_args(argv)
    tenant = load_tenant_config(args.tenant)
    ingestion = load_ingestion_config()
    embedding = load_embedding_config()
    output_dir = Path(args.output_dir) if args.output_dir else repo_root() / "data" / args.tenant
    print(
        f"tenant={tenant.tenant_id} provider={embedding.provider} "
        f"collection={embedding.collection_name} variant={args.variant} "
        f"chunk_tokens={ingestion.chunk_tokens} overlap={ingestion.chunk_overlap}"
    )

    if args.from_crawl:
        crawl_path = Path(args.from_crawl)
        pages = load_pages(crawl_path)
    elif args.crawl:
        pages = asyncio.run(crawl_website(tenant, ingestion, max_pages_per_seed=args.max_pages))
        crawl_path = output_dir / "crawled_pages.jsonl"
        write_jsonl(crawl_path, pages)
        print(f"Wrote crawl to {crawl_path}")
    else:
        raise SystemExit("Provide --from-crawl <path> or --crawl")

    ingest_pages(args.tenant, pages, variant=args.variant, output_dir=output_dir)


if __name__ == "__main__":
    main()
