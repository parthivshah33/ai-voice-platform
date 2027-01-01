"""Delete one tenant's local crawl/ingest artifacts and Qdrant points."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend" / "src"))

from voicerag.core.config import load_tenant_config  # noqa: E402
from voicerag.ingestion.pipeline import purge_tenant_artifacts, purge_tenant_vectors  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description="Purge one tenant's ingestion artifacts and Qdrant vectors.")
    parser.add_argument("--tenant", required=True, help="Tenant id whose data and points should be removed")
    parser.add_argument(
        "--local-only",
        action="store_true",
        help="Skip Qdrant. Use when Docker is not running, then rerun without this flag",
    )
    args = parser.parse_args()
    tenant = load_tenant_config(args.tenant).tenant_id
    for path in purge_tenant_artifacts(tenant):
        print(f"Removed: {path}")
    if args.local_only:
        print("Skipped Qdrant purge (--local-only).")
        return
    print(f"Deleted {purge_tenant_vectors(tenant)} Qdrant points for tenant {tenant}")


if __name__ == "__main__":
    main()
