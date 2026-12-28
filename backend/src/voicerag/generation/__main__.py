"""CLI: python -m voicerag.generation --tenant <tenant_id> --query "..."."""
from __future__ import annotations

import argparse
import asyncio

from voicerag.core.config import load_embedding_config, load_generation_config, load_tenant_config
from voicerag.generation.reply import reply


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Retrieve tenant context and stream a grounded answer.")
    parser.add_argument("--tenant", required=True, help="Tenant id from backend/config/tenants/<tenant>.yaml")
    parser.add_argument("--query", required=True, help="Caller question")
    return parser


async def _run(tenant_id: str, query: str) -> None:
    tenant = load_tenant_config(tenant_id)
    generation = load_generation_config()
    embedding = load_embedding_config()
    print(
        f"tenant={tenant.tenant_id} provider={generation.provider} model={generation.model_id} "
        f"collection={embedding.collection_name}"
    )
    result, tokens = await reply(tenant.tenant_id, query, [])
    print(f"is_confident={result.is_confident} hits={len(result.chunks)}")
    async for chunk in tokens:
        print(chunk, end="", flush=True)
    print()


def main(argv: list[str] | None = None) -> None:
    args = build_parser().parse_args(argv)
    asyncio.run(_run(args.tenant, args.query))


if __name__ == "__main__":
    main()
