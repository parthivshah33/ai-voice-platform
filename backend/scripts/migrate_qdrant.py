"""Upload the existing embedding cache to the Docker Qdrant server."""
from pathlib import Path

from qdrant_client import QdrantClient

from voicerag.infra.vector_store import ensure_collection, tenant_count

COLLECTION = "chunks__baai_bge_base_en_v1_5"
TENANT_ID = "zerodha"


if __name__ == "__main__":
    repo_root = Path(__file__).resolve().parents[2]
    directory = repo_root / "notebooks" / "data"
    client = QdrantClient(url="http://localhost:6333", timeout=60)
    try:
        ensure_collection(
            client,
            COLLECTION,
            TENANT_ID,
            directory / "zerodha_chunks.jsonl",
            directory / "embeddings__zerodha__baai_bge_base_en_v1_5.npy",
            directory / "embeddings__zerodha__baai_bge_base_en_v1_5.ids.json",
        )
        info = client.get_collection(COLLECTION)
        print("Tenant points:", tenant_count(client, COLLECTION, TENANT_ID))
        print("Collection points:", client.count(COLLECTION, exact=True).count)
        print("Indexed vectors:", info.indexed_vectors_count, "Status:", info.status)
    finally:
        client.close()
