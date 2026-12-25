"""Load component YAML, tenant overrides, and environment switches."""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml
from dotenv import load_dotenv

from voicerag.core.errors import ConfigError
from voicerag.core.paths import config_dir, repo_root


def _read_yaml(path: Path) -> dict[str, Any]:
    if not path.exists():
        raise ConfigError(f"Missing config file: {path}")
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    if not isinstance(data, dict):
        raise ConfigError(f"Config file must be a mapping: {path}")
    return data


def load_environment() -> None:
    """Load `.env` from the repository root if it exists."""
    load_dotenv(repo_root() / ".env", override=False)
    hf_home = os.getenv("HF_HOME")
    if hf_home:
        hf_path = Path(hf_home)
        if not hf_path.is_absolute():
            hf_path = repo_root() / hf_path
        os.environ.setdefault("HF_HOME", str(hf_path))


def embedding_provider() -> str:
    """Return the active embedding provider from the environment."""
    load_environment()
    provider = os.getenv("EMBEDDING_PROVIDER", "huggingface").strip().lower()
    if provider not in {"huggingface", "openai"}:
        raise ConfigError("EMBEDDING_PROVIDER must be huggingface or openai")
    return provider


def qdrant_url() -> str:
    """Return the Qdrant URL."""
    load_environment()
    return os.getenv("QDRANT_URL", "http://localhost:6333")


@dataclass(frozen=True)
class IngestionConfig:
    """Crawl, chunk, and upsert knobs."""

    max_depth: int
    max_pages_per_seed: int
    exclude_external_links: bool
    pruning_threshold: float
    pruning_threshold_type: str
    pruning_min_word_threshold: int
    excluded_tags: list[str]
    tracking_params: list[str]
    markdown_fields: list[str]
    chunk_tokens: int
    chunk_overlap: int
    merge_below: int
    min_chunk_tokens: int
    tokenizer: str
    source_type: str
    upsert_batch_size: int
    hnsw_m: int
    hnsw_ef_construct: int


@dataclass(frozen=True)
class TenantConfig:
    """Tenant site settings."""

    tenant_id: str
    site_url: str
    seed_urls: list[str]
    collection_suffix: str
    allow_hosts: list[str]


@dataclass(frozen=True)
class EmbeddingProviderConfig:
    """One embedding backend."""

    provider: str
    model_id: str
    dimensions: int
    distance: str
    batch_size: int
    query_prefix: str
    document_prefix: str
    collection_name: str
    max_seq_length: int | None = None
    device: str | None = None
    normalize: bool = True


def load_ingestion_config() -> IngestionConfig:
    """Load crawl and chunk settings from `ingestion.yaml`."""
    data = _read_yaml(config_dir() / "ingestion.yaml")
    crawl = data["crawl"]
    chunk = data["chunk"]
    upsert = data["upsert"]
    return IngestionConfig(
        max_depth=int(crawl["max_depth"]),
        max_pages_per_seed=int(crawl["max_pages_per_seed"]),
        exclude_external_links=bool(crawl["exclude_external_links"]),
        pruning_threshold=float(crawl["pruning_threshold"]),
        pruning_threshold_type=str(crawl["pruning_threshold_type"]),
        pruning_min_word_threshold=int(crawl["pruning_min_word_threshold"]),
        excluded_tags=list(crawl["excluded_tags"]),
        tracking_params=list(crawl["tracking_params"]),
        markdown_fields=list(chunk["markdown_fields"]),
        chunk_tokens=int(chunk["chunk_tokens"]),
        chunk_overlap=int(chunk["chunk_overlap"]),
        merge_below=int(chunk["merge_below"]),
        min_chunk_tokens=int(chunk["min_chunk_tokens"]),
        tokenizer=str(chunk["tokenizer"]),
        source_type=str(chunk["source_type"]),
        upsert_batch_size=int(upsert["batch_size"]),
        hnsw_m=int(upsert["hnsw_m"]),
        hnsw_ef_construct=int(upsert["hnsw_ef_construct"]),
    )


def load_tenant_config(tenant_id: str) -> TenantConfig:
    """Load tenant overrides from `backend/config/tenants/<tenant>.yaml`."""
    data = _read_yaml(config_dir() / "tenants" / f"{tenant_id}.yaml")
    return TenantConfig(
        tenant_id=str(data["tenant_id"]),
        site_url=str(data["site_url"]),
        seed_urls=list(data["seed_urls"]),
        collection_suffix=str(data["collection_suffix"]),
        allow_hosts=list(data.get("allow_hosts") or []),
    )


def load_embedding_config(provider: str | None = None) -> EmbeddingProviderConfig:
    """Load the active embedding backend block."""
    provider = provider or embedding_provider()
    data = _read_yaml(config_dir() / "embeddings.yaml")
    if provider not in data:
        raise ConfigError(f"embeddings.yaml has no block for {provider}")
    block = data[provider]
    return EmbeddingProviderConfig(
        provider=provider,
        model_id=str(block["model_id"]),
        dimensions=int(block["dimensions"]),
        distance=str(block["distance"]),
        batch_size=int(block["batch_size"]),
        query_prefix=str(block.get("query_prefix") or ""),
        document_prefix=str(block.get("document_prefix") or ""),
        collection_name=str(block["collection_name"]),
        max_seq_length=int(block["max_seq_length"]) if block.get("max_seq_length") else None,
        device=str(block["device"]) if block.get("device") else None,
        normalize=bool(block.get("normalize", True)),
    )
