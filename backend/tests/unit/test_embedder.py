"""Embedding provider switch."""
import os
import unittest
from unittest.mock import patch

from voicerag.infra.embedder import HuggingFaceEmbedder, OpenAIEmbedder, get_embedder


class EmbedderSwitchTests(unittest.TestCase):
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

    def test_unknown_provider_raises(self) -> None:
        with patch.dict(os.environ, {"EMBEDDING_PROVIDER": "other"}, clear=False):
            with self.assertRaises(ValueError):
                get_embedder()


if __name__ == "__main__":
    unittest.main()
