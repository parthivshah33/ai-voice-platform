"""Embedding provider switch."""
import os
import unittest
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np

from voicerag.core.config import EmbeddingProviderConfig, load_embedding_config
from voicerag.infra.embedder import (
    GeminiEmbedder,
    HuggingFaceEmbedder,
    OpenAIEmbedder,
    _openai_embedder,
    get_embedder,
)


def _gemini_config() -> EmbeddingProviderConfig:
    return EmbeddingProviderConfig(
        provider="gemini",
        model_id="gemini-embedding-2",
        dimensions=768,
        distance="cosine",
        batch_size=8,
        query_prefix="task: question answering | query: ",
        document_prefix="title: none | text: ",
        collection_name="chunks__gemini_embedding_2_768",
        normalize=True,
    )


def _openai_config(**overrides) -> EmbeddingProviderConfig:
    values = dict(
        provider="openai",
        model_id="text-embedding-3-small",
        dimensions=1536,
        distance="cosine",
        batch_size=2,
        query_prefix="",
        document_prefix="",
        collection_name="chunks__text_embedding_3_small",
        normalize=True,
    )
    values.update(overrides)
    return EmbeddingProviderConfig(**values)


class FakeOpenAIEmbeddings:
    def __init__(self) -> None:
        self.calls: list[dict] = []

    def create(self, model, input, dimensions=None):
        texts = list(input)
        self.calls.append({"model": model, "input": texts, "dimensions": dimensions})
        data = []
        for index, text in enumerate(texts):
            vector = [0.0] * 1536
            vector[0] = 3.0
            vector[1] = 4.0
            vector[2] = float(len(text))
            data.append(SimpleNamespace(index=index, embedding=vector))
        data.reverse()
        return SimpleNamespace(data=data)


class FakeOpenAIClient:
    def __init__(self) -> None:
        self.embeddings = FakeOpenAIEmbeddings()


class FakeGeminiModels:
    def __init__(self) -> None:
        self.calls: list[dict] = []

    def embed_content(self, model, contents, config=None):
        self.calls.append({"model": model, "contents": list(contents), "config": config})
        embeddings = [SimpleNamespace(values=[3.0, 4.0] + [0.0] * 766) for _ in contents]
        return SimpleNamespace(embeddings=embeddings)


class FakeGeminiClient:
    def __init__(self) -> None:
        self.models = FakeGeminiModels()


class EmbedderSwitchTests(unittest.TestCase):
    def setUp(self) -> None:
        _openai_embedder.cache_clear()
        self.addCleanup(_openai_embedder.cache_clear)

    def test_huggingface_provider_selects_local_backend(self) -> None:
        with patch.dict(os.environ, {"EMBEDDING_PROVIDER": "huggingface"}, clear=False):
            embedder = get_embedder()
        self.assertIsInstance(embedder, HuggingFaceEmbedder)
        self.assertEqual(embedder.dimensions, 768)
        self.assertEqual(embedder.collection_name, "chunks__baai_bge_base_en_v1_5")

    def test_openai_provider_selects_api_backend(self) -> None:
        with patch.dict(
            os.environ,
            {"EMBEDDING_PROVIDER": "openai", "OPENAI_API_KEY": "test-key"},
            clear=False,
        ):
            embedder = get_embedder()
        self.assertIsInstance(embedder, OpenAIEmbedder)
        self.assertEqual(embedder.dimensions, 1536)
        self.assertEqual(embedder.collection_name, "chunks__text_embedding_3_small")

    def test_openai_provider_reuses_one_embedder(self) -> None:
        with patch.dict(
            os.environ,
            {"EMBEDDING_PROVIDER": "openai", "OPENAI_API_KEY": "test-key"},
            clear=False,
        ):
            with patch("voicerag.infra.embedder.OpenAIEmbedder") as constructed:
                constructed.side_effect = lambda config: SimpleNamespace(
                    dimensions=config.dimensions,
                    collection_name=config.collection_name,
                )
                first = get_embedder()
                second = get_embedder()
        constructed.assert_called_once()
        self.assertIs(first, second)

    def test_gemini_provider_selects_gemini_backend(self) -> None:
        with patch.dict(
            os.environ,
            {
                "EMBEDDING_PROVIDER": "gemini",
                "GEMINI_API_KEY": "test-key",
                "APP_ENV": "production",
            },
            clear=False,
        ):
            with patch("voicerag.infra.embedder.GeminiEmbedder") as constructed:
                constructed.side_effect = lambda config: SimpleNamespace(
                    dimensions=config.dimensions,
                    collection_name=config.collection_name,
                    provider="gemini",
                )
                embedder = get_embedder()
        self.assertEqual(embedder.collection_name, "chunks__gemini_embedding_2_768_qa")
        constructed.assert_called_once()

    def test_unknown_provider_raises(self) -> None:
        with patch.dict(os.environ, {"EMBEDDING_PROVIDER": "other"}, clear=False):
            with self.assertRaises(ValueError):
                get_embedder()


class OpenAIEmbedderTests(unittest.TestCase):
    def test_batches_documents_and_restores_index_order(self) -> None:
        client = FakeOpenAIClient()
        embedder = OpenAIEmbedder(_openai_config(), client=client)
        documents = embedder.embed_documents(["alpha", "beta", "gamma"])
        self.assertEqual(documents.shape, (3, 1536))
        self.assertEqual(len(client.embeddings.calls), 2)
        self.assertEqual(client.embeddings.calls[0]["input"], ["alpha", "beta"])
        self.assertEqual(client.embeddings.calls[1]["input"], ["gamma"])
        self.assertEqual(client.embeddings.calls[0]["model"], "text-embedding-3-small")
        self.assertEqual(client.embeddings.calls[0]["dimensions"], 1536)
        self.assertGreater(float(documents[0][2]), float(documents[1][2]))
        self.assertAlmostEqual(float(np.linalg.norm(documents[0])), 1.0, places=5)

    def test_query_uses_configured_dimensions(self) -> None:
        client = FakeOpenAIClient()
        embedder = OpenAIEmbedder(_openai_config(), client=client)
        query = embedder.embed_query("find alpha")
        self.assertEqual(query.shape, (1536,))
        self.assertEqual(client.embeddings.calls[0]["input"], ["find alpha"])
        self.assertEqual(client.embeddings.calls[0]["dimensions"], 1536)
        self.assertAlmostEqual(float(np.linalg.norm(query)), 1.0, places=5)

    def test_missing_api_key_raises(self) -> None:
        with patch.dict(os.environ, {"OPENAI_API_KEY": ""}, clear=False):
            with self.assertRaises(RuntimeError) as raised:
                OpenAIEmbedder(_openai_config())
        self.assertIn("OPENAI_API_KEY", str(raised.exception))


class GeminiEmbedderTests(unittest.TestCase):
    def test_configured_embedding_2_prefixes(self) -> None:
        config = load_embedding_config("gemini")
        self.assertEqual(config.query_prefix, "task: question answering | query: ")
        self.assertEqual(config.document_prefix, "title: none | text: ")

    def test_embedding_2_formats_queries_and_documents_without_task_type(self) -> None:
        client = FakeGeminiClient()
        embedder = GeminiEmbedder(_gemini_config(), client=client)
        documents = embedder.embed_documents(["alpha", "beta"])
        query = embedder.embed_query("find alpha")
        self.assertEqual(documents.shape, (2, 768))
        self.assertEqual(query.shape, (768,))
        self.assertAlmostEqual(float(np.linalg.norm(query)), 1.0, places=5)
        self.assertEqual(client.models.calls[0]["model"], "gemini-embedding-2")
        self.assertEqual(_task_type(client.models.calls[0]["config"]), "")
        self.assertEqual(_task_type(client.models.calls[1]["config"]), "")
        self.assertEqual(
            [item.parts[0].text for item in client.models.calls[0]["contents"]],
            ["title: none | text: alpha", "title: none | text: beta"],
        )
        self.assertEqual(
            client.models.calls[1]["contents"][0].parts[0].text,
            "task: question answering | query: find alpha",
        )
        self.assertEqual(_output_dims(client.models.calls[0]["config"]), 768)

    def test_embedding_001_uses_task_type_without_prefixes(self) -> None:
        client = FakeGeminiClient()
        config = _gemini_config().model_copy(update={"model_id": "gemini-embedding-001"})
        embedder = GeminiEmbedder(config, client=client)
        embedder.embed_documents(["alpha"])
        embedder.embed_query("find alpha")
        self.assertEqual(client.models.calls[0]["contents"], ["alpha"])
        self.assertEqual(_task_type(client.models.calls[0]["config"]), "RETRIEVAL_DOCUMENT")
        self.assertEqual(_task_type(client.models.calls[1]["config"]), "RETRIEVAL_QUERY")


def _task_type(config) -> str:
    if config is None:
        return ""
    if isinstance(config, dict):
        return str(config.get("task_type") or "")
    return str(getattr(config, "task_type", "") or "")


def _output_dims(config) -> int | None:
    if config is None:
        return None
    if isinstance(config, dict):
        value = config.get("output_dimensionality")
    else:
        value = getattr(config, "output_dimensionality", None)
    return None if value is None else int(value)


if __name__ == "__main__":
    unittest.main()
