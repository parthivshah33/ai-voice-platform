"""Shared local vector client and query embedder for a demo server."""
from contextlib import closing, contextmanager
from functools import partial

from qdrant_client import QdrantClient

from voicerag.core.config import load_agent_config, load_embedding_config, load_ingestion_config, qdrant_url
from voicerag.infra.embedder import get_embedder
from voicerag.infra.vector_store import ensure_collection_exists


def ensure_search_collection() -> None:
    """Create the active collection only when it is missing, so a server can start empty."""
    embedding = load_embedding_config()
    ingestion = load_ingestion_config()
    with closing(QdrantClient(url=qdrant_url(), timeout=60)) as client:
        if not client.collection_exists(embedding.collection_name):
            ensure_collection_exists(
                client,
                embedding.collection_name,
                embedding.dimensions,
                hnsw_m=ingestion.hnsw_m,
                hnsw_ef_construct=ingestion.hnsw_ef_construct,
            )


@contextmanager
def local_search():
    """Warm up local retrieval before accepting calls. Close after the event loop drains."""
    config = load_embedding_config()
    timeout = load_agent_config().search_seconds
    # Avoid the measured IPv6 retry for the default local Docker endpoint on Windows.
    endpoint = qdrant_url()
    if endpoint == "http://localhost:6333":
        endpoint = "http://127.0.0.1:6333"
    with closing(QdrantClient(url=endpoint, timeout=timeout)) as client:
        try:
            info = client.get_collection(config.collection_name)
        except Exception as exc:
            raise ValueError(
                f"Could not open Qdrant collection {config.collection_name} "
                f"for embedding provider {config.provider}: {exc}"
            ) from exc
        if info.config.params.vectors.size != config.dimensions or "tenant_id" not in info.payload_schema:
            raise ValueError("Embedding dimensions or tenant index mismatch")
        embedder = get_embedder()
        embedder.embed_query("warm up")
        yield client, embedder
