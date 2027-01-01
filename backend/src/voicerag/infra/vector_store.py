"""Reuse one shared collection and upsert each tenant's embeddings."""
from __future__ import annotations

import json
import uuid
from pathlib import Path

import numpy as np
from qdrant_client import models


def tenant_filter(tenant: str) -> models.Filter:
    """Return a Qdrant filter that keeps only one tenant's points."""
    return models.Filter(
        must=[models.FieldCondition(key="tenant_id", match=models.MatchValue(value=tenant))]
    )


def delete_collection(client, collection: str) -> bool:
    """Drop a collection when it exists."""
    if not client.collection_exists(collection):
        return False
    client.delete_collection(collection_name=collection)
    return True


def tenant_count(client, collection, tenant) -> int:
    """Count points that belong to one tenant."""
    if not client.collection_exists(collection):
        return 0
    return client.count(
        collection_name=collection,
        count_filter=tenant_filter(tenant),
        exact=True,
    ).count


def delete_tenant_points(client, collection: str, tenant: str) -> int:
    """Delete one tenant's points and return how many there were."""
    count = tenant_count(client, collection, tenant)
    if count:
        client.delete(
            collection_name=collection,
            points_selector=models.FilterSelector(filter=tenant_filter(tenant)),
            wait=True,
        )
    return count


def point_id(tenant: str, chunk_id: str) -> str:
    """Stable Qdrant point id for a tenant chunk."""
    return str(uuid.uuid5(uuid.NAMESPACE_URL, f"{tenant}:{chunk_id}"))


def ensure_tenant_index(client, collection) -> None:
    """Create or refresh the tenant_id payload index with is_tenant=true."""
    schema = client.get_collection(collection).payload_schema or {}
    current = schema.get("tenant_id")
    params = getattr(current, "params", None) if current is not None else None
    if current is not None and getattr(params, "is_tenant", False):
        return
    if current is not None:
        try:
            client.delete_payload_index(collection_name=collection, field_name="tenant_id")
        except Exception:
            pass
    client.create_payload_index(
        collection_name=collection,
        field_name="tenant_id",
        field_schema=models.KeywordIndexParams(
            type=models.KeywordIndexType.KEYWORD,
            is_tenant=True,
        ),
    )


def ensure_collection_exists(client, collection: str, vector_size: int, hnsw_m: int = 16, hnsw_ef_construct: int = 128) -> None:
    """Create the shared collection when it is missing."""
    if client.collection_exists(collection):
        info = client.get_collection(collection)
        existing_size = info.config.params.vectors.size
        if existing_size != vector_size:
            raise RuntimeError(
                f"Collection {collection} has size {existing_size}, expected {vector_size}. "
                "Use a separate collection for each embedding provider."
            )
        ensure_tenant_index(client, collection)
        return
    client.create_collection(
        collection_name=collection,
        vectors_config=models.VectorParams(size=vector_size, distance=models.Distance.COSINE),
        hnsw_config=models.HnswConfigDiff(m=hnsw_m, ef_construct=hnsw_ef_construct, full_scan_threshold=1000),
        optimizers_config=models.OptimizersConfigDiff(indexing_threshold=128, default_segment_number=1),
    )
    ensure_tenant_index(client, collection)


def load_tenant_cache(tenant, chunks_path, cache_npy, cache_ids):
    """Load a tenant chunk file and aligned embedding cache."""
    chunks = {}
    with Path(chunks_path).open(encoding="utf-8") as handle:
        for line in handle:
            if line.strip():
                chunk = json.loads(line)
                if chunk["tenant_id"] == tenant:
                    chunks[chunk["chunk_id"]] = chunk
    ids = json.loads(Path(cache_ids).read_text(encoding="utf-8"))
    vectors = np.load(cache_npy, allow_pickle=False)
    if vectors.ndim != 2 or len(ids) != len(vectors) or len(set(ids)) != len(ids):
        raise ValueError("Invalid embedding cache")
    if set(ids) != set(chunks) or not ids or not np.isfinite(vectors).all():
        raise ValueError("Cached IDs must match the tenant chunks and vectors must be finite")
    return chunks, ids, vectors


def ensure_collection(client, collection, tenant, chunks_path, cache_npy, cache_ids):
    """Import a cached tenant embedding set. Used by the migrate script."""
    chunks, ids, vectors = load_tenant_cache(tenant, chunks_path, cache_npy, cache_ids)
    ensure_collection_exists(client, collection, vectors.shape[1])

    existing = tenant_count(client, collection, tenant)
    if existing == len(ids):
        print(f"Reusing {collection} for tenant {tenant} ({existing} points)")
        return
    if existing:
        raise RuntimeError(
            f"Partial import for tenant {tenant} in {collection}: {existing}/{len(ids)}. Inspect before retrying."
        )

    try:
        upsert_tenant_vectors(client, collection, tenant, chunks, ids, vectors, batch_size=128)
        imported = tenant_count(client, collection, tenant)
        if imported != len(ids):
            raise RuntimeError("Imported tenant point count does not match cache")
    except Exception:
        print(f"Import interrupted. Inspect {collection} before retrying.")
        raise
    print(f"Imported {len(ids)} cached vectors for tenant {tenant} into {collection}")


def upsert_tenant_vectors(
    client,
    collection: str,
    tenant: str,
    chunks: dict[str, dict],
    ids: list[str],
    vectors: np.ndarray,
    batch_size: int = 128,
) -> None:
    """Upsert one tenant's points in batches."""
    for start in range(0, len(ids), batch_size):
        points = [
            models.PointStruct(
                id=point_id(tenant, ids[index]),
                vector=vectors[index].astype("float32").tolist(),
                payload=chunks[ids[index]],
            )
            for index in range(start, min(start + batch_size, len(ids)))
        ]
        client.upsert(collection_name=collection, points=points, wait=True)


def delete_stale_tenant_points(client, collection: str, tenant: str, keep_ids: set[str]) -> int:
    """Delete this tenant's points whose chunk ids are not in the latest ingest."""
    if not client.collection_exists(collection):
        return 0
    stale: list[str] = []
    offset = None
    while True:
        records, offset = client.scroll(
            collection_name=collection,
            scroll_filter=tenant_filter(tenant),
            limit=256,
            offset=offset,
            with_payload=True,
            with_vectors=False,
        )
        for record in records:
            chunk_id = (record.payload or {}).get("chunk_id")
            if chunk_id not in keep_ids:
                stale.append(record.id)
        if offset is None:
            break
    if stale:
        client.delete(collection_name=collection, points_selector=models.PointIdsList(points=stale), wait=True)
    return len(stale)


def search_tenant(
    client,
    collection: str,
    tenant: str,
    query_vector,
    top_k: int,
    score_threshold: float | None = None,
):
    """Return the nearest tenant points for one query vector."""
    vector = query_vector.tolist() if hasattr(query_vector, "tolist") else list(query_vector)
    result = client.query_points(
        collection_name=collection,
        query=vector,
        query_filter=tenant_filter(tenant),
        limit=top_k,
        score_threshold=score_threshold,
        with_payload=True,
        with_vectors=False,
    )
    return list(result.points)


def replace_tenant_chunks(
    client,
    collection: str,
    tenant: str,
    chunks: list[dict],
    vectors: np.ndarray,
    batch_size: int = 128,
    hnsw_m: int = 16,
    hnsw_ef_construct: int = 128,
) -> int:
    """Upsert the latest tenant chunks, then delete stale points for that tenant."""
    if len(chunks) != len(vectors):
        raise ValueError("Chunk count must match vector count")
    ensure_collection_exists(
        client,
        collection,
        int(vectors.shape[1]),
        hnsw_m=hnsw_m,
        hnsw_ef_construct=hnsw_ef_construct,
    )
    by_id = {chunk["chunk_id"]: chunk for chunk in chunks}
    ids = [chunk["chunk_id"] for chunk in chunks]
    upsert_tenant_vectors(client, collection, tenant, by_id, ids, vectors, batch_size=batch_size)
    delete_stale_tenant_points(client, collection, tenant, set(ids))
    count = tenant_count(client, collection, tenant)
    if count != len(ids):
        raise RuntimeError(f"Tenant point count {count} does not match chunk count {len(ids)}")
    return count
