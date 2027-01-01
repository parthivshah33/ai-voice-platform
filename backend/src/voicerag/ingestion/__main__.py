"""CLI: python -m voicerag.ingestion --tenant <id> [--from-crawl <path>] [--variant <name>]."""
from __future__ import annotations

import argparse
import asyncio
from pathlib import Path

from voicerag.core.config import load_embedding_config, load_ingestion_config, load_tenant_config
from voicerag.ingestion.pipeline import (
    crawl_and_ingest,
    ingest_from_crawl,
    purge_tenant_artifacts,
    purge_tenant_vectors,
    tenant_output_dir,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Crawl a tenant website, then chunk, embed, and upsert into Qdrant."
    )
    parser.add_argument("--tenant", required=True, help="Tenant id from backend/config/tenants/<tenant>.yaml")
    parser.add_argument(
        "--from-crawl",
        dest="from_crawl",
        help="Skip crawling and ingest from an existing crawl JSONL path",
    )
    parser.add_argument("--variant", default="raw_markdown", help="Markdown field to chunk")
    parser.add_argument("--max-pages", type=int, default=None, help="Optional crawl page cap per seed")
    parser.add_argument("--output-dir", default=None, help="Directory for crawl/chunk/cache outputs")
    parser.add_argument(
        "--purge",
        action="store_true",
        help="Delete this tenant's local artifacts and Qdrant points before running",
    )
    parser.add_argument(
        "--purge-only",
        action="store_true",
        help="Delete this tenant's local artifacts and Qdrant points, then exit",
    )
    return parser


def main(argv: list[str] | None = None) -> None:
    args = build_parser().parse_args(argv)
    tenant = load_tenant_config(args.tenant)
    ingestion = load_ingestion_config()
    embedding = load_embedding_config()
    output_dir = Path(args.output_dir) if args.output_dir else tenant_output_dir(args.tenant)
    print(
        f"tenant={tenant.tenant_id} provider={embedding.provider} "
        f"collection={embedding.collection_name} variant={args.variant} "
        f"chunk_tokens={ingestion.chunk_tokens} overlap={ingestion.chunk_overlap}"
    )

    if args.purge or args.purge_only:
        removed = purge_tenant_artifacts(args.tenant, output_dir=output_dir)
        for path in removed:
            print(f"Removed local artifact: {path}")
        points = purge_tenant_vectors(args.tenant)
        if points:
            print(f"Deleted {points} Qdrant points for tenant {args.tenant}")
        if not removed and not points:
            print("Nothing to purge locally or in Qdrant.")
        if args.purge_only:
            return

    if args.from_crawl:
        ingest_from_crawl(
            args.tenant,
            Path(args.from_crawl),
            variant=args.variant,
            output_dir=output_dir,
        )
        return

    asyncio.run(
        crawl_and_ingest(
            args.tenant,
            variant=args.variant,
            output_dir=output_dir,
            max_pages_per_seed=args.max_pages,
        )
    )


if __name__ == "__main__":
    main()