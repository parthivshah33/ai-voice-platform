"""Delete local crawl/ingest artifacts and drop the active Qdrant collection."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend" / "src"))

from voicerag.ingestion.pipeline import purge_tenant_artifacts, purge_vector_store  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description="Purge tenant ingestion artifacts and Qdrant vectors.")
    parser.add_argument("--tenant", required=True, help="Tenant id whose data/ subtree should be removed")
    parser.add_argument(
        "--local-only",
        action="store_true",
        help="Skip Qdrant. Use when Docker is not running; wipe the volume later with compose down -v",
    )
    args = parser.parse_args()
    for path in purge_tenant_artifacts(args.tenant):
        print(f"Removed: {path}")
    if args.local_only:
        print("Skipped Qdrant purge (--local-only).")
        return
    for name in purge_vector_store():
        print(f"Dropped collection: {name}")


if __name__ == "__main__":
    main()