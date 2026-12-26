"""CLI: python -m voicerag.retrieval --tenant zerodha --query "..."."""
from __future__ import annotations

import argparse
import asyncio

from voicerag.core.config import load_embedding_config, load_retrieval_config, load_tenant_config
from voicerag.retrieval.retrieve import retrieve
from voicerag.retrieval.search import chunk_context_text


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Dense-search one tenant and print the top chunks.")
    parser.add_argument("--tenant", required=True, help="Tenant id from backend/config/tenants/<tenant>.yaml")
    parser.add_argument("--query", required=True, help="Search query")
    parser.add_argument("--top-k", dest="top_k", type=int, default=None, help="Override retrieval.yaml top_k")
    parser.add_argument(
        "--confidence-threshold",
        dest="confidence_threshold",
        type=float,
        default=None,
        help="Override retrieval.yaml confidence_threshold",
    )
    return parser


def main(argv: list[str] | None = None) -> None:
    args = build_parser().parse_args(argv)
    tenant = load_tenant_config(args.tenant)
    retrieval = load_retrieval_config()
    embedding = load_embedding_config()
    updates = {}
    if args.top_k is not None:
        updates["top_k"] = args.top_k
    if args.confidence_threshold is not None:
        updates["confidence_threshold"] = args.confidence_threshold
    if updates:
        retrieval = retrieval.model_copy(update=updates)
    print(
        f"tenant={tenant.tenant_id} provider={embedding.provider} "
        f"collection={embedding.collection_name} top_k={retrieval.top_k} "
        f"confidence_threshold={retrieval.confidence_threshold}"
    )
    result = asyncio.run(retrieve(tenant.tenant_id, args.query, config=retrieval))
    print(f"is_confident={result.is_confident} hits={len(result.chunks)}")
    for index, scored in enumerate(result.chunks, start=1):
        preview = chunk_context_text(scored.chunk).replace("\n", " ")[:160]
        print(f"{index:02d} {scored.score:.3f} | {scored.chunk.url}\n    {preview}")


if __name__ == "__main__":
    main()
