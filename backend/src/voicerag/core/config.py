"""Load component YAML, tenant overrides, and environment switches."""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import yaml
from dotenv import load_dotenv
from pydantic import BaseModel, ConfigDict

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


class IngestionConfig(BaseModel):
    """Crawl, chunk, and upsert knobs."""

    model_config = ConfigDict(frozen=True)

    max_depth: int
    max_pages_per_seed: int
    exclude_external_links: bool
    pruning_threshold: float
    pruning_threshold_type: str
    pruning_min_word_threshold: int
    excluded_tags: list[str]
    tracking_params: list[str]
    skip_path_segments: list[str]
    skip_query_params: list[str]
    skip_extensions: list[str]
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


class TenantConfig(BaseModel):
    """Tenant site settings and prompt data."""

    model_config = ConfigDict(frozen=True)

    tenant_id: str
    display_name: str
    site_url: str
    seed_urls: list[str]
    collection_suffix: str
    allow_hosts: list[str]
    policy_lines: list[str]


class EmbeddingProviderConfig(BaseModel):
    """One embedding backend."""

    model_config = ConfigDict(frozen=True)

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


class GenerationConfig(BaseModel):
    """Answer-LLM knobs loaded from generation.yaml."""

    model_config = ConfigDict(frozen=True)

    provider: str
    model_id: str | None
    base_url: str
    api_key_env: str
    temperature: float
    max_tokens: int
    history_turns: int
    refusal_text: str


class RetrievalConfig(BaseModel):
    """Dense search and confidence-gate knobs."""

    model_config = ConfigDict(frozen=True)

    top_k: int
    fetch_k: int
    mmr_enabled: bool
    mmr_lambda: float
    reranker_enabled: bool
    reranker_model_id: str
    confidence_threshold: float | None


class JudgeConfig(BaseModel):
    """DeepEval judge LLM settings."""

    model_config = ConfigDict(frozen=True)

    provider: str
    model_id: str
    api_base_url: str


class GoldenColumnMap(BaseModel):
    """Maps canonical eval field names to golden-file column names."""

    model_config = ConfigDict(frozen=True)

    golden_id: str
    tenant_id: str
    input: str
    expected_output: str
    answerable: str
    split: str
    query_type: str
    style: str
    statements: str


class GoldenStatementColumnMap(BaseModel):
    """Maps canonical statement fields to golden statement keys."""

    model_config = ConfigDict(frozen=True)

    text: str
    quote: str
    url: str


class GoldenSourceConfig(BaseModel):
    """Golden dataset location and column map."""

    model_config = ConfigDict(frozen=True)

    path: str
    format: str
    columns: GoldenColumnMap
    statement_columns: GoldenStatementColumnMap
    crawl_path: str
    crawl_markdown_field: str
    manifest_path: str


class EvalsConfig(BaseModel):
    """Eval split, metrics, judge, and golden mapping."""

    model_config = ConfigDict(frozen=True)

    judge: JudgeConfig
    split: str
    metrics: list[str]
    generation_metrics: list[str]
    geval_correctness_criteria: str
    bootstrap_samples: int
    deepeval_version: str
    golden: GoldenSourceConfig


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
        skip_path_segments=list(crawl["skip_path_segments"]),
        skip_query_params=list(crawl["skip_query_params"]),
        skip_extensions=list(crawl["skip_extensions"]),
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
    display_name = str(data.get("display_name") or "").strip()
    policy_lines = [str(line).strip() for line in (data.get("policy_lines") or []) if str(line).strip()]
    if not display_name:
        raise ConfigError(f"Tenant {tenant_id} is missing display_name")
    if not policy_lines:
        raise ConfigError(f"Tenant {tenant_id} is missing policy_lines")
    return TenantConfig(
        tenant_id=str(data["tenant_id"]),
        display_name=display_name,
        site_url=str(data["site_url"]),
        seed_urls=list(data["seed_urls"]),
        collection_suffix=str(data["collection_suffix"]),
        allow_hosts=list(data.get("allow_hosts") or []),
        policy_lines=policy_lines,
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


def load_generation_config() -> GenerationConfig:
    """Load answer-LLM settings from `generation.yaml`."""
    data = _read_yaml(config_dir() / "generation.yaml")
    model_id = data.get("model_id")
    return GenerationConfig(
        provider=str(data["provider"]),
        model_id=None if model_id in (None, "") else str(model_id),
        base_url=str(data["base_url"]),
        api_key_env=str(data["api_key_env"]),
        temperature=float(data["temperature"]),
        max_tokens=int(data["max_tokens"]),
        history_turns=int(data["history_turns"]),
        refusal_text=str(data["refusal_text"]),
    )


def require_generation_runtime(config: GenerationConfig | None = None) -> tuple[GenerationConfig, str]:
    """Return generation config and API key, or raise if a real LLM call cannot run."""
    load_environment()
    generation = config or load_generation_config()
    if not generation.model_id:
        raise ConfigError("generation.yaml model_id is required for a real answer LLM call")
    api_key = os.getenv(generation.api_key_env, "").strip()
    if not api_key:
        raise ConfigError(f"{generation.api_key_env} is required for generation provider {generation.provider}")
    return generation, api_key


def load_retrieval_config() -> RetrievalConfig:
    """Load dense-search settings from `retrieval.yaml`."""
    data = _read_yaml(config_dir() / "retrieval.yaml")
    threshold = data.get("confidence_threshold")
    return RetrievalConfig(
        top_k=int(data["top_k"]),
        fetch_k=int(data.get("fetch_k") or data["top_k"]),
        mmr_enabled=bool(data.get("mmr_enabled", False)),
        mmr_lambda=float(data.get("mmr_lambda", 0.6)),
        reranker_enabled=bool(data.get("reranker_enabled", False)),
        reranker_model_id=str(data.get("reranker_model_id") or ""),
        confidence_threshold=None if threshold is None else float(threshold),
    )


def load_evals_config() -> EvalsConfig:
    """Load eval judge, split, metrics, and golden column mapping."""
    data = _read_yaml(config_dir() / "evals.yaml")
    judge = data["judge"]
    golden = data["golden"]
    columns = golden["columns"]
    statement_columns = golden["statement_columns"]
    return EvalsConfig(
        judge=JudgeConfig(
            provider=str(judge["provider"]),
            model_id=str(judge["model_id"]),
            api_base_url=str(judge["api_base_url"]),
        ),
        split=str(data["split"]),
        metrics=list(data["metrics"]),
        generation_metrics=list(data.get("generation_metrics") or []),
        geval_correctness_criteria=str(data.get("geval_correctness_criteria") or ""),
        bootstrap_samples=int(data["bootstrap_samples"]),
        deepeval_version=str(data["deepeval_version"]),
        golden=GoldenSourceConfig(
            path=str(golden["path"]),
            format=str(golden["format"]),
            columns=GoldenColumnMap(
                golden_id=str(columns["golden_id"]),
                tenant_id=str(columns["tenant_id"]),
                input=str(columns["input"]),
                expected_output=str(columns["expected_output"]),
                answerable=str(columns["answerable"]),
                split=str(columns["split"]),
                query_type=str(columns["query_type"]),
                style=str(columns["style"]),
                statements=str(columns["statements"]),
            ),
            statement_columns=GoldenStatementColumnMap(
                text=str(statement_columns["text"]),
                quote=str(statement_columns["quote"]),
                url=str(statement_columns["url"]),
            ),
            crawl_path=str(golden["crawl_path"]),
            crawl_markdown_field=str(golden.get("crawl_markdown_field") or "raw_markdown"),
            manifest_path=str(golden.get("manifest_path") or "evals/golden/MANIFEST.json"),
        ),
    )
