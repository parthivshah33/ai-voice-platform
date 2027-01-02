"""Crawl tenant sites and turn pages into searchable vectors."""
from __future__ import annotations

import json
import shutil
from collections.abc import Callable
from pathlib import Path

import numpy as np
from qdrant_client import QdrantClient

from voicerag.core.config import (
    load_embedding_config,
    load_ingestion_config,
    load_tenant_config,
    qdrant_url,
)
from voicerag.core.errors import NoContentError, VoiceragError
from voicerag.core.models import IngestionSummary, JobStage
from voicerag.core.paths import repo_root
from voicerag.infra.embedder import get_embedder
from voicerag.infra.vector_store import delete_tenant_points, replace_tenant_chunks
from voicerag.ingestion.chunker import chunk_pages
from voicerag.ingestion.crawler import crawl_website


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


def tenant_output_dir(tenant_id: str, output_dir: Path | None = None) -> Path:
    """Return the directory used for one tenant's crawl and ingest artifacts."""
    return output_dir or (repo_root() / "data" / tenant_id)


def purge_tenant_artifacts(tenant_id: str, output_dir: Path | None = None) -> list[str]:
    """Remove local crawl, chunk, and embedding files for one tenant."""
    removed: list[str] = []
    root = repo_root() / "data"
    targets = [tenant_output_dir(tenant_id, output_dir)]
    targets.extend(root.glob(f"{tenant_id}_*.jsonl"))
    seen: set[Path] = set()
    for target in targets:
        if target in seen:
            continue
        seen.add(target)
        if not target.exists():
            continue
        if target.is_dir():
            shutil.rmtree(target)
        else:
            target.unlink()
        removed.append(str(target))
    return removed


def purge_tenant_vectors(tenant_id: str, collection: str | None = None) -> int:
    """Delete one tenant's points from the shared collection. Other tenants stay."""
    name = collection or load_embedding_config().collection_name
    client = QdrantClient(url=qdrant_url(), timeout=60)
    try:
        return delete_tenant_points(client, name, tenant_id)
    except Exception as exc:
        raise VoiceragError(f"Could not reach Qdrant at {qdrant_url()}: {exc}") from exc
    finally:
        client.close()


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
) -> IngestionSummary:
    """Chunk, embed, and upsert one tenant. Returns a short run summary."""
    ingestion = load_ingestion_config()
    tenant = load_tenant_config(tenant_id)
    embedding = load_embedding_config()
    output_dir = tenant_output_dir(tenant_id, output_dir)
    chunks = chunk_pages(pages, tenant.tenant_id, ingestion, variant=variant)
    if not chunks:
        raise NoContentError("Chunker produced no chunks")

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
        summary = IngestionSummary(
            tenant_id=tenant.tenant_id,
            provider=embedding.provider,
            model_id=embedding.model_id,
            collection=embedding.collection_name,
            pages=len(pages),
            chunks=len(chunks),
            points=count,
            chunk_path=str(chunk_path),
        )
        print(
            "Ingestion complete | "
            f"provider={summary.provider} collection={summary.collection} "
            f"chunks={summary.chunks} points={summary.points} "
            f"chunk_tokens={ingestion.chunk_tokens} overlap={ingestion.chunk_overlap}"
        )
        return summary
    finally:
        client.close()


async def crawl_and_ingest(
    tenant_id: str,
    variant: str | None = "raw_markdown",
    output_dir: Path | None = None,
    max_pages_per_seed: int | None = None,
    on_stage: Callable[[JobStage], None] | None = None,
) -> IngestionSummary:
    """Crawl a tenant website, save JSONL under data/, then chunk, embed, and upsert."""
    tenant = load_tenant_config(tenant_id)
    ingestion = load_ingestion_config()
    output_dir = tenant_output_dir(tenant_id, output_dir)
    if on_stage:
        on_stage("crawling")
    pages = await crawl_website(tenant, ingestion, max_pages_per_seed=max_pages_per_seed)
    crawl_path = output_dir / "crawled_pages.jsonl"
    write_jsonl(crawl_path, pages)
    print(f"Wrote crawl to {crawl_path}")
    if on_stage:
        on_stage("indexing")
    summary = ingest_pages(tenant_id, pages, variant=variant, output_dir=output_dir)
    return summary.model_copy(update={"crawl_path": str(crawl_path)})


def ingest_from_crawl(
    tenant_id: str,
    crawl_path: Path,
    variant: str | None = "raw_markdown",
    output_dir: Path | None = None,
) -> IngestionSummary:
    """Chunk, embed, and upsert from an existing crawl JSONL."""
    pages = load_pages(crawl_path)
    summary = ingest_pages(tenant_id, pages, variant=variant, output_dir=output_dir)
    return summary.model_copy(update={"crawl_path": str(crawl_path)})
