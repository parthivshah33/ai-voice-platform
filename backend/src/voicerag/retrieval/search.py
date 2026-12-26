"""Turn Qdrant hits into scored tenant chunks."""
from __future__ import annotations

from voicerag.core.models import Chunk, ScoredChunk
from voicerag.infra.vector_store import search_tenant


def chunk_from_payload(payload: dict) -> Chunk:
    """Build a Chunk from a Qdrant payload written by ingestion."""
    headings = payload.get("headings") or {}
    if not isinstance(headings, dict):
        headings = {}
    return Chunk(
        chunk_id=str(payload.get("chunk_id") or ""),
        tenant_id=str(payload.get("tenant_id") or ""),
        source_type=str(payload.get("source_type") or "website"),
        url=str(payload.get("url") or ""),
        title=str(payload.get("title") or ""),
        headings={str(key): str(value) for key, value in headings.items()},
        context=str(payload.get("context") or ""),
        text=str(payload.get("text") or ""),
        tokens=int(payload.get("tokens") or 0),
        chunk_index=int(payload.get("chunk_index") or 0),
    )


def chunk_context_text(chunk: Chunk) -> str:
    """Return the same context+text string used when the chunk was embedded."""
    if chunk.context:
        return f"{chunk.context}\n{chunk.text}"
    return chunk.text


def scored_chunks_from_hits(hits) -> list[ScoredChunk]:
    """Convert Qdrant scored points into ScoredChunk rows."""
    scored: list[ScoredChunk] = []
    for hit in hits:
        payload = hit.payload or {}
        scored.append(ScoredChunk(chunk=chunk_from_payload(payload), score=float(hit.score)))
    return scored


def search_chunks(client, collection: str, tenant: str, query_vector, top_k: int) -> list[ScoredChunk]:
    """Dense-search one tenant and return scored chunks."""
    hits = search_tenant(client, collection, tenant, query_vector, top_k, score_threshold=None)
    return scored_chunks_from_hits(hits)
