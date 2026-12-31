"""Warmup path for chat, Streamlit, and voice retrieval."""
import os
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from voicerag.core.config import load_embedding_config
from voicerag.infra.local_search import local_search


class FakeEmbedder:
    def __init__(self) -> None:
        self.queries: list[str] = []

    def embed_query(self, text: str):
        self.queries.append(text)
        return [0.1, 0.2]


class FakeQdrant:
    def __init__(self, *, size: int, missing: bool = False) -> None:
        self.size = size
        self.missing = missing
        self.closed = False
        self.requested: list[str] = []

    def get_collection(self, name: str):
        self.requested.append(name)
        if self.missing:
            raise RuntimeError(f"Not found: Collection {name} doesn't exist!")
        return SimpleNamespace(
            config=SimpleNamespace(params=SimpleNamespace(vectors=SimpleNamespace(size=self.size))),
            payload_schema={"tenant_id": {}},
        )

    def close(self) -> None:
        self.closed = True


class LocalSearchProviderTests(unittest.TestCase):
    def test_openai_provider_warms_matching_collection(self) -> None:
        config = load_embedding_config("openai")
        client = FakeQdrant(size=config.dimensions)
        embedder = FakeEmbedder()
        with patch.dict(os.environ, {"EMBEDDING_PROVIDER": "openai"}, clear=False):
            with patch("voicerag.infra.local_search.QdrantClient", return_value=client):
                with patch("voicerag.infra.local_search.get_embedder", return_value=embedder):
                    with local_search() as (got_client, got_embedder):
                        self.assertIs(got_client, client)
                        self.assertIs(got_embedder, embedder)
        self.assertEqual(client.requested, [config.collection_name])
        self.assertEqual(embedder.queries, ["warm up"])
        self.assertTrue(client.closed)

    def test_huggingface_provider_still_warms_local_collection(self) -> None:
        config = load_embedding_config("huggingface")
        client = FakeQdrant(size=config.dimensions)
        embedder = FakeEmbedder()
        with patch.dict(os.environ, {"EMBEDDING_PROVIDER": "huggingface"}, clear=False):
            with patch("voicerag.infra.local_search.QdrantClient", return_value=client):
                with patch("voicerag.infra.local_search.get_embedder", return_value=embedder):
                    with local_search() as (got_client, got_embedder):
                        self.assertIs(got_client, client)
                        self.assertIs(got_embedder, embedder)
        self.assertEqual(client.requested, ["chunks__baai_bge_base_en_v1_5"])
        self.assertEqual(embedder.queries, ["warm up"])

    def test_missing_collection_names_provider_and_collection(self) -> None:
        config = load_embedding_config("openai")
        client = FakeQdrant(size=config.dimensions, missing=True)
        with patch.dict(os.environ, {"EMBEDDING_PROVIDER": "openai"}, clear=False):
            with patch("voicerag.infra.local_search.QdrantClient", return_value=client):
                with self.assertRaises(ValueError) as raised:
                    with local_search():
                        pass
        message = str(raised.exception)
        self.assertIn("openai", message)
        self.assertIn(config.collection_name, message)
        self.assertTrue(client.closed)
