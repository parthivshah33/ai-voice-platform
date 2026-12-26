"""Retrieve tenant chunks for one query."""
from __future__ import annotations

import asyncio

from qdrant_client import QdrantClient

from voicerag.core.config import RetrievalConfig, load_embedding_config, load_retrieval_config, qdrant_url
from voicerag.core.models import RetrievalResult, TenantId
from voicerag.infra.embedder import get_embedder
from voicerag.retrieval.confidence import is_retrieval_confident
from voicerag.retrieval.search import search_chunks


def retrieve_sync(
    tenant_id: TenantId | str,
    query: str,
    *,
    config: RetrievalConfig | None = None,
    embedder=None,
    client=None,
    collection: str | None = None,
) -> RetrievalResult:
    """Embed the query, dense-search the tenant, then apply the confidence gate."""
    retrieval = config or load_retrieval_config()
    active_embedder = embedder or get_embedder()
    collection_name = collection or getattr(active_embedder, "collection_name", None) or load_embedding_config().collection_name
    owns_client = client is None
    qdrant = client or QdrantClient(url=qdrant_url(), timeout=60)
    try:
        vector = active_embedder.embed_query(query)
        chunks = search_chunks(qdrant, collection_name, str(tenant_id), vector, retrieval.top_k)
        return RetrievalResult(
            query=query,
            chunks=chunks,
            is_confident=is_retrieval_confident(chunks, retrieval.confidence_threshold),
        )
    finally:
        if owns_client:
            qdrant.close()


async def retrieve(
    tenant_id: TenantId | str,
    query: str,
    *,
    config: RetrievalConfig | None = None,
    embedder=None,
    client=None,
    collection: str | None = None,
) -> RetrievalResult:
    """Async wrapper around dense tenant retrieval."""
    return await asyncio.to_thread(
        retrieve_sync,
        tenant_id,
        query,
        config=config,
        embedder=embedder,
        client=client,
        collection=collection,
    )
