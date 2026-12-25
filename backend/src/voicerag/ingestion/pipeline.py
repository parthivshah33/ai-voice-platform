"""Turn crawled pages into tenant vectors."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from qdrant_client import QdrantClient

from voicerag.core.config import (
    load_embedding_config,
    load_ingestion_config,
    load_tenant_config,
    qdrant_url,
)
from voicerag.core.paths import repo_root
from voicerag.infra.embedder import get_embedder
from voicerag.infra.vector_store import replace_tenant_chunks, tenant_count
from voicerag.ingestion.chunker import chunk_pages


def load_pages(path: Path) -> list[dict]:
    """Read a crawl JSONL file."""
    pages = []
    with path.open(encoding="utf-8") as handle:
        for line in handle:
            if line.strip():
                pages.append(json.loads(line))
    return pages


def write_jsonl(path: Path, rows: list[dict]) -> None:
    """Write JSONL under a new path."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")


def document_text(chunk: dict) -> str:
    """Match the notebook: embed context and text together."""
    context = chunk.get("context") or ""
    text = chunk["text"]
    return f"{context}\n{text}" if context else text


def ingest_pages(
    tenant_id: str,
    pages: list[dict],
    variant: str | None = None,
    output_dir: Path | None = None,
) -> dict:
    """Chunk, embed, and upsert one tenant. Returns a short run summary."""
    ingestion = load_ingestion_config()
    tenant = load_tenant_config(tenant_id)
    embedding = load_embedding_config()
    output_dir = output_dir or (repo_root() / "data" / tenant_id)
    chunks = chunk_pages(pages, tenant.tenant_id, ingestion, variant=variant)
    if not chunks:
        raise RuntimeError("Chunker produced no chunks")

    chunk_path = output_dir / "chunks.jsonl"
    write_jsonl(chunk_path, chunks)

    embedder = get_embedder()
    texts = [document_text(chunk) for chunk in chunks]
    vectors = embedder.embed_documents(texts)
    cache_npy = output_dir / f"embeddings__{embedding.provider}.npy"
    cache_ids = output_dir / f"embeddings__{embedding.provider}.ids.json"
    np.save(cache_npy, vectors)
    cache_ids.write_text(json.dumps([chunk["chunk_id"] for chunk in chunks]), encoding="utf-8")

    client = QdrantClient(url=qdrant_url(), timeout=60)
    try:
        count = replace_tenant_chunks(
            client,
            embedding.collection_name,
            tenant.tenant_id,
            chunks,
            vectors,
            batch_size=ingestion.upsert_batch_size,
            hnsw_m=ingestion.hnsw_m,
            hnsw_ef_construct=ingestion.hnsw_ef_construct,
        )
        summary = {
            "tenant_id": tenant.tenant_id,
            "provider": embedding.provider,
            "model_id": embedding.model_id,
            "collection": embedding.collection_name,
            "pages": len(pages),
            "chunks": len(chunks),
            "points": count,
            "chunk_path": str(chunk_path),
        }
        print(
            "Ingestion complete | "
            f"provider={summary['provider']} collection={summary['collection']} "
            f"chunks={summary['chunks']} points={summary['points']} "
            f"chunk_tokens={ingestion.chunk_tokens} overlap={ingestion.chunk_overlap}"
        )
        return summary
    finally:
        client.close()


def tenant_point_count(tenant_id: str) -> int:
    """Return the current Qdrant point count for a tenant."""
    embedding = load_embedding_config()
    client = QdrantClient(url=qdrant_url(), timeout=60)
    try:
        return tenant_count(client, embedding.collection_name, tenant_id)
    finally:
        client.close()
