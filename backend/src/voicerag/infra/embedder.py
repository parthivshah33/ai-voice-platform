"""Document and query embedders selected by EMBEDDING_PROVIDER."""
from __future__ import annotations

import os
from functools import lru_cache
from threading import Lock
from typing import Protocol

import numpy as np

from voicerag.core.config import EmbeddingProviderConfig, load_embedding_config, load_environment


class Embedder(Protocol):
    """Shared embedder interface."""

    dimensions: int
    collection_name: str

    def embed_documents(self, texts: list[str]) -> np.ndarray:
        """Embed document texts."""

    def embed_query(self, text: str) -> np.ndarray:
        """Embed one query."""


class HuggingFaceEmbedder:
    """Local BGE embedder used for non-production and golden parity."""

    def __init__(self, config: EmbeddingProviderConfig) -> None:
        load_environment()
        from sentence_transformers import SentenceTransformer
        import torch

        device = config.device or "cpu"
        if device == "cuda" and not torch.cuda.is_available():
            device = "cpu"
        self.config = config
        self.dimensions = config.dimensions
        self.collection_name = config.collection_name
        self.model = SentenceTransformer(config.model_id, device=device)
        if config.max_seq_length:
            self.model.max_seq_length = config.max_seq_length

    def embed_documents(self, texts: list[str]) -> np.ndarray:
        prefixed = [f"{self.config.document_prefix}{text}" for text in texts]
        vectors = self.model.encode(
            prefixed,
            batch_size=self.config.batch_size,
            normalize_embeddings=self.config.normalize,
            convert_to_numpy=True,
            show_progress_bar=False,
        )
        return np.asarray(vectors, dtype="float32")

    def embed_query(self, text: str) -> np.ndarray:
        vector = self.model.encode(
            f"{self.config.query_prefix}{text}",
            normalize_embeddings=self.config.normalize,
            convert_to_numpy=True,
        )
        return np.asarray(vector, dtype="float32")


class OpenAIEmbedder:
    """Production OpenAI embeddings API backend."""

    def __init__(self, config: EmbeddingProviderConfig, client=None) -> None:
        load_environment()
        api_key = os.getenv("OPENAI_API_KEY")
        if client is None and not api_key:
            raise RuntimeError("OPENAI_API_KEY is required when EMBEDDING_PROVIDER=openai")
        if client is None:
            from openai import OpenAI

            client = OpenAI(api_key=api_key)
        self.client = client
        self.config = config
        self.dimensions = config.dimensions
        self.collection_name = config.collection_name

    def embed_documents(self, texts: list[str]) -> np.ndarray:
        return self._embed(texts)

    def embed_query(self, text: str) -> np.ndarray:
        return self._embed([text])[0]

    def _embed(self, texts: list[str]) -> np.ndarray:
        vectors: list[list[float]] = []
        batch_size = self.config.batch_size
        for start in range(0, len(texts), batch_size):
            batch = texts[start : start + batch_size]
            response = self.client.embeddings.create(
                model=self.config.model_id,
                input=batch,
                dimensions=self.config.dimensions,
            )
            ordered = sorted(response.data, key=lambda item: item.index)
            vectors.extend(item.embedding for item in ordered)
        array = np.asarray(vectors, dtype="float32")
        if self.config.normalize:
            array = _normalize_rows(array)
        return array


def _normalize_rows(array: np.ndarray) -> np.ndarray:
    norms = np.linalg.norm(array, axis=1, keepdims=True)
    norms[norms == 0] = 1
    return array / norms


class GeminiEmbedder:
    """Gemini embeddings API backend."""

    def __init__(self, config: EmbeddingProviderConfig, client=None) -> None:
        load_environment()
        api_key = os.getenv("GEMINI_API_KEY")
        if client is None and not api_key:
            raise RuntimeError("GEMINI_API_KEY is required when EMBEDDING_PROVIDER=gemini")
        if client is None:
            from google import genai

            client = genai.Client(api_key=api_key)
        self.client = client
        self.config = config
        self.dimensions = config.dimensions
        self.collection_name = config.collection_name

    def embed_documents(self, texts: list[str]) -> np.ndarray:
        return self._embed(texts, task_type="RETRIEVAL_DOCUMENT")

    def embed_query(self, text: str) -> np.ndarray:
        return self._embed([text], task_type="RETRIEVAL_QUERY")[0]

    def _embed(self, texts: list[str], *, task_type: str) -> np.ndarray:
        from google.genai.types import Content, EmbedContentConfig, Part

        vectors: list[list[float]] = []
        batch_size = self.config.batch_size
        model_id = self.config.model_id.removeprefix("models/")
        embedding_2 = model_id.startswith("gemini-embedding-2")
        options = {"output_dimensionality": self.config.dimensions}
        if not embedding_2:
            options["task_type"] = task_type
        embed_config = EmbedContentConfig(**options)
        for start in range(0, len(texts), batch_size):
            batch = texts[start : start + batch_size]
            if embedding_2:
                prefix = self.config.query_prefix if task_type == "RETRIEVAL_QUERY" else self.config.document_prefix
                # Separate Content objects produce one vector per text with Embedding 2.
                contents = [Content(parts=[Part(text=f"{prefix}{text}")]) for text in batch]
            else:
                contents = batch
            response = self.client.models.embed_content(
                model=self.config.model_id,
                contents=contents,
                config=embed_config,
            )
            if len(response.embeddings or []) != len(batch):
                raise RuntimeError("Gemini returned an unexpected number of embeddings")
            vectors.extend(list(item.values) for item in response.embeddings)
        array = np.asarray(vectors, dtype="float32")
        if self.config.normalize or self.config.dimensions != 3072:
            array = _normalize_rows(array)
        return array


_model_load_lock = Lock()


@lru_cache(maxsize=1)
def _huggingface_embedder(config: EmbeddingProviderConfig) -> HuggingFaceEmbedder:
    return HuggingFaceEmbedder(config)


@lru_cache(maxsize=1)
def _openai_embedder(config: EmbeddingProviderConfig) -> OpenAIEmbedder:
    return OpenAIEmbedder(config)


def get_embedder(provider: str | None = None) -> HuggingFaceEmbedder | OpenAIEmbedder | GeminiEmbedder:
    """Reuse the local model or OpenAI client for the active configuration."""
    load_environment()
    if provider is None:
        provider = os.getenv("EMBEDDING_PROVIDER", "huggingface")
    provider = provider.strip().lower()
    if provider not in {"huggingface", "openai", "gemini"}:
        raise ValueError(f"Unknown embedding provider: {provider}")
    config = load_embedding_config(provider)
    if provider == "huggingface":
        # Concurrent cache misses can otherwise load the same model twice.
        with _model_load_lock:
            return _huggingface_embedder(config)
    if provider == "openai":
        with _model_load_lock:
            return _openai_embedder(config)
    return GeminiEmbedder(config)
