"""Reuse one shared collection and upsert each tenant's cached embeddings."""
import json
import uuid
from pathlib import Path

import numpy as np
from qdrant_client import models


def tenant_filter(tenant: str) -> models.Filter:
    return models.Filter(
        must=[models.FieldCondition(key="tenant_id", match=models.MatchValue(value=tenant))]
    )


def tenant_count(client, collection, tenant) -> int:
    if not client.collection_exists(collection):
        return 0
    return client.count(
        collection_name=collection,
        count_filter=tenant_filter(tenant),
        exact=True,
    ).count


def ensure_tenant_index(client, collection) -> None:
    schema = client.get_collection(collection).payload_schema or {}
    if "tenant_id" in schema:
        return
    client.create_payload_index(
        collection_name=collection,
        field_name="tenant_id",
        field_schema=models.PayloadSchemaType.KEYWORD,
    )


def load_tenant_cache(tenant, chunks_path, cache_npy, cache_ids):
    chunks = {}
    with Path(chunks_path).open(encoding="utf-8") as f:
        for line in f:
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
    chunks, ids, vectors = load_tenant_cache(tenant, chunks_path, cache_npy, cache_ids)

    if not client.collection_exists(collection):
        client.create_collection(
            collection_name=collection,
            vectors_config=models.VectorParams(size=vectors.shape[1], distance=models.Distance.COSINE),
            hnsw_config=models.HnswConfigDiff(m=16, ef_construct=128, full_scan_threshold=1000),
            optimizers_config=models.OptimizersConfigDiff(indexing_threshold=128, default_segment_number=1),
        )

    ensure_tenant_index(client, collection)

    existing = tenant_count(client, collection, tenant)
    if existing == len(ids):
        print(f"Reusing {collection} for tenant {tenant} ({existing} points)")
        return
    if existing:
        raise RuntimeError(
            f"Partial import for tenant {tenant} in {collection}: {existing}/{len(ids)}. Inspect before retrying."
        )

    try:
        for start in range(0, len(ids), 128):
            points = [
                models.PointStruct(
                    id=str(uuid.uuid5(uuid.NAMESPACE_URL, f"{tenant}:{ids[i]}")),
                    vector=vectors[i].astype("float32").tolist(),
                    payload=chunks[ids[i]],
                )
                for i in range(start, min(start + 128, len(ids)))
            ]
            client.upsert(collection_name=collection, points=points, wait=True)
        imported = tenant_count(client, collection, tenant)
        if imported != len(ids):
            raise RuntimeError("Imported tenant point count does not match cache")
    except Exception:
        # Preserve partial imports for inspection. Never delete an existing collection.
        print(f"Import interrupted. Inspect {collection} before retrying.")
        raise
    print(f"Imported {len(ids)} cached vectors for tenant {tenant} into {collection}")
