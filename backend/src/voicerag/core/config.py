"""Load component YAML, tenant overrides, and environment switches."""
from __future__ import annotations

import ipaddress
import os
import tempfile
import threading
from pathlib import Path
from typing import Annotated, Any, TypeVar
from urllib.parse import urlsplit

import yaml
from dotenv import load_dotenv
from pydantic import BaseModel, ConfigDict, Field, StringConstraints, ValidationError, field_validator, model_validator

from voicerag.core.errors import ConfigError, SourceLimitError, TenantExistsError, UnsafeUrlError
from voicerag.core.models import AddSourceRequest, CreateTenantRequest, PolicyLine
from voicerag.core.paths import config_dir, repo_root

# Serializes tenant YAML writes inside one process. Run one API process.
_tenant_write_lock = threading.Lock()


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
    if provider not in {"huggingface", "openai", "gemini"}:
        raise ConfigError("EMBEDDING_PROVIDER must be huggingface, openai, or gemini")
    return provider


def app_env() -> str:
    """Return development or production. Missing APP_ENV means development."""
    load_environment()
    value = os.getenv("APP_ENV", "development").strip().lower() or "development"
    if value not in {"development", "production"}:
        raise ConfigError("APP_ENV must be development or production")
    return value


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
    company_summary: str | None = None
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


class LlmProviderConfig(BaseModel):
    """One LLM host from llm.yaml."""

    model_config = ConfigDict(frozen=True)

    name: str
    client: str
    api_key_env: str
    base_url: str | None = None


class LlmTaskConfig(BaseModel):
    """Resolved provider and model for one task."""

    model_config = ConfigDict(frozen=True)
    reasoning_effort: str | None = None

    task: str
    provider: str
    client: str
    model_id: str
    api_key_env: str
    base_url: str | None = None
    timeout_seconds: float
    max_retries: int
    retry_backoff_seconds: float
    fallback_provider: str | None = None
    fallback_model_id: str | None = None


class LlmConfig(BaseModel):
    """Providers, task maps, production lock, and resilience stubs."""

    model_config = ConfigDict(frozen=True)

    providers: dict[str, LlmProviderConfig]
    tasks: dict[str, dict[str, str]]
    production: dict[str, dict[str, str]]
    timeout_seconds: float
    max_retries: int
    retry_backoff_seconds: float
    fallback: dict[str, dict[str, str | None]]


class GenerationConfig(BaseModel):
    """Resolved answer-LLM task plus generation.yaml knobs."""

    model_config = ConfigDict(frozen=True)
    reasoning_effort: str | None = None

    provider: str
    client: str
    model_id: str | None
    base_url: str | None
    api_key_env: str
    temperature: float
    max_tokens: int
    history_turns: int
    refusal_text: str
    timeout_seconds: float = 30
    max_retries: int = 0
    retry_backoff_seconds: float = 1
    fallback_provider: str | None = None
    fallback_model_id: str | None = None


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
    """Resolved DeepEval judge settings from the eval task."""

    model_config = ConfigDict(frozen=True)
    reasoning_effort: str | None = None

    provider: str
    client: str
    model_id: str
    api_key_env: str
    api_base_url: str | None = None
    timeout_seconds: float = 30
    max_retries: int = 0
    retry_backoff_seconds: float = 1
    fallback_provider: str | None = None
    fallback_model_id: str | None = None


class GoldenColumnMap(BaseModel):
    """Maps canonical eval field names to golden-file column names."""

    model_config = ConfigDict(frozen=True)

    golden_id: str
    tenant_id: str
    input: str
    expected_output: str
    answerable: str
    split: str


class GoldenSourceConfig(BaseModel):
    """Golden dataset location and column map."""

    model_config = ConfigDict(frozen=True)

    path: str
    format: str
    columns: GoldenColumnMap
    crawl_path: str
    crawl_markdown_field: str
    manifest_path: str


EVAL_METRIC_NAMES = frozenset(
    {
        "contextual_recall",
        "contextual_precision",
        "contextual_relevancy",
        "faithfulness",
        "answer_relevancy",
        "correctness",
    }
)

NonEmptyText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class RubricLevel(BaseModel):
    """One GEval rubric level. Ranges are inclusive integers from 0 to 10."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    score_range: tuple[int, int]
    expected_outcome: NonEmptyText

    @field_validator("score_range")
    @classmethod
    def _check_range(cls, value: tuple[int, int]) -> tuple[int, int]:
        start, end = value
        if not 0 <= start <= end <= 10:
            raise ValueError(f"score_range {list(value)} must be ordered and within 0 to 10")
        return value


class GEvalConfig(BaseModel):
    """Fixed GEval evaluation steps and rubric."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    evaluation_steps: list[NonEmptyText] = Field(min_length=1)
    rubric: list[RubricLevel] = Field(min_length=1)

    @field_validator("rubric")
    @classmethod
    def _check_levels(cls, levels: list[RubricLevel]) -> list[RubricLevel]:
        for previous, current in zip(levels, levels[1:]):
            if current.score_range[0] != previous.score_range[1] + 1:
                raise ValueError("rubric levels must be in ascending order with no gaps or overlaps")
        if levels[0].score_range[0] == levels[-1].score_range[1]:
            raise ValueError("rubric must cover at least two distinct scores")
        return levels


class GenerationEvalConfig(BaseModel):
    """Scoring and reporting knobs for generation evals."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    penalize_ambiguous_claims: bool = True
    max_answer_words: int = Field(default=100, ge=1)
    max_consecutive_errors: int = Field(default=3, ge=1)


class AgentReplies(BaseModel):
    """Recovery wording for blocked, empty, and failed turns."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    decline_unsafe: str
    recovery: str
    repeat: str


class AgentConfig(BaseModel):
    """Call-scoped agent history, tool budget, and turn deadlines."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    temperature: float
    max_tokens: int
    history_turns: int
    max_tool_calls_from_history: int
    tool_call_limit: int
    search_seconds: float
    response_seconds: float
    turn_seconds: float
    cancel_grace_seconds: float
    replies: AgentReplies


class GuardrailsConfig(BaseModel):
    """Caller-text, spoken-output, and call-length checks."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    input_limit: int
    max_answer_chars: int
    max_call_seconds: float
    idle_seconds: float
    blocked_phrases: list[str]
    output_pattern: str
    rules: str


class VoiceConfig(BaseModel):
    """Local Pipecat speech, VAD, and delivery knobs."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    stt_model_id: str
    tts_model_id: str
    fixed_reply: str
    stop_seconds: float
    first_audio_seconds: float
    delivery_margin_seconds: float
    flushes_per_minute: int
    vad_enabled: bool
    interrupt_delay_seconds: float


class ApiConfig(BaseModel):
    """API bind address and in-memory limits."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    host: str
    port: int = Field(ge=1, le=65535)
    requests_per_minute: int = Field(ge=1)
    conversation_idle_seconds: float = Field(gt=0)
    max_conversations: int = Field(ge=1)
    max_voice_calls: int = Field(ge=1)
    # Hang up a call that has not connected, or has gone quiet, for this long.
    voice_connect_seconds: float = Field(gt=0)
    voice_silence_seconds: float = Field(gt=0)
    # How long a new caller waits for a line that is just closing.
    voice_busy_wait_seconds: float = Field(ge=0)
    max_sources: int = Field(ge=1, le=20)
    session_days: int = Field(ge=1)
    default_policy_lines: list[PolicyLine] = Field(min_length=1, max_length=20)
    # Login and signup attempts per client address.
    auth_attempts_per_minute: int = Field(ge=1)


class IceServerConfig(BaseModel):
    """One STUN or TURN server for WebRTC calls."""

    model_config = ConfigDict(frozen=True)

    urls: str
    username: str | None = None
    credential: str | None = None


def load_ice_servers() -> list[IceServerConfig]:
    """Read optional STUN_URL and TURN_* settings from the environment."""
    load_environment()
    servers = []
    stun = os.getenv("STUN_URL", "").strip()
    if stun:
        servers.append(IceServerConfig(urls=stun))
    turn = os.getenv("TURN_URL", "").strip()
    if turn:
        servers.append(
            IceServerConfig(
                urls=turn,
                username=os.getenv("TURN_USERNAME", "").strip() or None,
                credential=os.getenv("TURN_CREDENTIAL", "").strip() or None,
            )
        )
    return servers


class WorkerConfig(BaseModel):
    """Job polling."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    poll_seconds: float = Field(gt=0)


class EvalsConfig(BaseModel):
    """Eval split, metrics, judge, and golden mapping."""

    model_config = ConfigDict(frozen=True)

    judge: JudgeConfig
    gemini_requests_per_minute: int = 12
    split: str
    metrics: list[str]
    generation_metrics: list[str]
    thresholds: dict[str, Annotated[float, Field(ge=0, le=1)] | None] = Field(default_factory=dict)
    geval_correctness: GEvalConfig | None = None
    generation_eval: GenerationEvalConfig = Field(default_factory=GenerationEvalConfig)
    bootstrap_samples: int
    deepeval_version: str
    golden: GoldenSourceConfig

    @field_validator("thresholds")
    @classmethod
    def _check_threshold_names(cls, value: dict[str, float | None]) -> dict[str, float | None]:
        unknown = sorted(set(value) - EVAL_METRIC_NAMES)
        if unknown:
            raise ValueError(f"unknown metric in thresholds: {', '.join(unknown)}")
        return value

    @model_validator(mode="after")
    def _check_correctness_rubric(self) -> "EvalsConfig":
        if "correctness" in self.generation_metrics and self.geval_correctness is None:
            raise ValueError("geval_correctness is required when correctness is a generation metric")
        return self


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


def tenant_path(tenant_id: str) -> Path:
    """Return the YAML path for a tenant id, refusing anything that is a path."""
    if not tenant_id or any(c in tenant_id for c in "/\\:") or ".." in tenant_id:
        raise ConfigError("Invalid tenant identifier")
    return config_dir() / "tenants" / f"{tenant_id}.yaml"


def load_tenant_config(tenant_id: str) -> TenantConfig:
    """Load tenant overrides from `backend/config/tenants/<tenant>.yaml`."""
    data = _read_yaml(tenant_path(tenant_id))
    if str(data.get("tenant_id", "")) != tenant_id:
        raise ConfigError("Tenant identifier mismatch")
    display_name = str(data.get("display_name") or "").strip()
    policy_lines = [str(line).strip() for line in (data.get("policy_lines") or []) if str(line).strip()]
    if not display_name:
        raise ConfigError(f"Tenant {tenant_id} is missing display_name")
    if not policy_lines:
        raise ConfigError(f"Tenant {tenant_id} is missing policy_lines")
    return TenantConfig(
        tenant_id=str(data["tenant_id"]),
        display_name=display_name,
        company_summary=data.get("company_summary"),
        site_url=str(data["site_url"]),
        seed_urls=list(data["seed_urls"]),
        collection_suffix=str(data["collection_suffix"]),
        allow_hosts=list(data.get("allow_hosts") or []),
        policy_lines=policy_lines,
    )


def _safe_hosts(url: str) -> list[str]:
    """Check a crawl URL and return its host with and without `www.`."""
    # Imported here because ingestion.urls imports this module.
    from voicerag.ingestion.urls import is_safe_url

    try:
        safe = is_safe_url(url)
        host = (urlsplit(url).hostname or "").lower()
    except ValueError:
        safe = False
    if not safe:
        raise UnsafeUrlError(f"Blocked unsafe URL: {url}")
    try:
        ipaddress.ip_address(host)
        return [host]
    except ValueError:
        return [host, host[4:] if host.startswith("www.") else f"www.{host}"]


def _hosts_for(urls: list[str], known: list[str] | None = None) -> list[str]:
    hosts = list(known or [])
    for url in urls:
        hosts += _safe_hosts(url)
    return list(dict.fromkeys(hosts))


def _write_tenant(path: Path, data: dict[str, Any]) -> None:
    """Replace a tenant YAML file in one step so readers never see half a file."""
    text = yaml.safe_dump(data, sort_keys=False, allow_unicode=True)
    handle, temp_name = tempfile.mkstemp(dir=path.parent, suffix=".tmp")
    try:
        with os.fdopen(handle, "w", encoding="utf-8") as stream:
            stream.write(text)
        os.replace(temp_name, path)
    finally:
        Path(temp_name).unlink(missing_ok=True)


def create_tenant_config(request: CreateTenantRequest) -> TenantConfig:
    """Write a new tenant YAML. Never overwrites an existing tenant."""
    seeds = request.seed_urls or [request.site_url]
    tenant = TenantConfig(
        tenant_id=request.tenant_id,
        display_name=request.display_name,
        company_summary=request.company_summary,
        site_url=request.site_url,
        seed_urls=seeds,
        collection_suffix=load_embedding_config().collection_name.removeprefix("chunks__"),
        allow_hosts=_hosts_for([request.site_url, *seeds]),
        policy_lines=request.policy_lines,
    )
    with _tenant_write_lock:
        path = tenant_path(tenant.tenant_id)
        if path.exists():
            raise TenantExistsError(f"Tenant {tenant.tenant_id} already exists")
        _write_tenant(path, tenant.model_dump(exclude_none=True))
    return tenant


def delete_tenant_config(tenant_id: str) -> None:
    """Remove a tenant YAML. Used to undo a signup that could not finish."""
    with _tenant_write_lock:
        tenant_path(tenant_id).unlink(missing_ok=True)


def set_tenant_sources(tenant_id: str, urls: list[str], max_sources: int) -> TenantConfig:
    """Replace the seed list and its allowed hosts. An unchanged list writes nothing."""
    # Imported here because ingestion.urls imports this module.
    from voicerag.ingestion.urls import normalize_url

    unique = list({normalize_url(url): url for url in urls}.values())
    if not unique or len(unique) > max_sources:
        raise SourceLimitError(f"Give between 1 and {max_sources} URLs")
    wanted = {normalize_url(url) for url in unique}
    current = load_tenant_config(tenant_id)
    if wanted == {normalize_url(url) for url in current.seed_urls}:
        return current
    hosts = _hosts_for(unique)
    with _tenant_write_lock:
        load_tenant_config(tenant_id)
        path = tenant_path(tenant_id)
        data = _read_yaml(path)
        data["seed_urls"] = unique
        data["allow_hosts"] = hosts
        updated = TenantConfig.model_validate(data)
        _write_tenant(path, data)
    return updated


def add_tenant_source(
    tenant_id: str, request: AddSourceRequest, max_sources: int | None = None
) -> TenantConfig:
    """Add a seed URL and its host. Rewrites the YAML, so comments are lost."""
    # Imported here because ingestion.urls imports this module.
    from voicerag.ingestion.urls import normalize_url

    new_hosts = _safe_hosts(request.url)
    with _tenant_write_lock:
        tenant = load_tenant_config(tenant_id)
        path = tenant_path(tenant_id)
        data = _read_yaml(path)
        seeds = list(tenant.seed_urls)
        if normalize_url(request.url) not in {normalize_url(seed) for seed in seeds}:
            if max_sources is not None and len(seeds) >= max_sources:
                raise SourceLimitError(f"At most {max_sources} URLs are allowed")
            seeds.append(request.url)
        # An empty allow list means any host, so list the existing ones before narrowing it.
        known = tenant.allow_hosts or _hosts_for([tenant.site_url, *tenant.seed_urls])
        data["seed_urls"] = seeds
        data["allow_hosts"] = list(dict.fromkeys([*known, *new_hosts]))
        updated = TenantConfig.model_validate(data)
        _write_tenant(path, data)
    return updated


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


def _optional_text(value: Any) -> str | None:
    if value in (None, "", "null"):
        return None
    return str(value)


def load_llm_config() -> LlmConfig:
    """Load provider, task, production, and resilience settings from `llm.yaml`."""
    data = _read_yaml(config_dir() / "llm.yaml")
    providers: dict[str, LlmProviderConfig] = {}
    for name, block in (data.get("providers") or {}).items():
        client = str(block.get("client") or "").strip()
        if client not in {"openai_like", "gemini"}:
            raise ConfigError(f"llm.yaml provider {name} client must be openai_like or gemini")
        providers[str(name)] = LlmProviderConfig(
            name=str(name),
            client=client,
            api_key_env=str(block["api_key_env"]),
            base_url=_optional_text(block.get("base_url")),
        )
    resilience = data.get("resilience") or {}
    fallback_raw = resilience.get("fallback") or {}
    fallback: dict[str, dict[str, str | None]] = {}
    for task_name, block in fallback_raw.items():
        fallback[str(task_name)] = {
            "provider": _optional_text((block or {}).get("provider")),
            "model_id": _optional_text((block or {}).get("model_id")),
        }
    return LlmConfig(
        providers=providers,
        tasks={str(name): dict(block) for name, block in (data.get("tasks") or {}).items()},
        production={str(name): dict(block) for name, block in (data.get("production") or {}).items()},
        timeout_seconds=float(resilience.get("timeout_seconds", 30)),
        max_retries=int(resilience.get("max_retries", 0)),
        retry_backoff_seconds=float(resilience.get("retry_backoff_seconds", 1)),
        fallback=fallback,
    )


def resolve_llm_task(task: str) -> LlmTaskConfig:
    """Resolve provider and model for generation or eval, applying the production lock."""
    if task not in {"generation", "agent", "eval"}:
        raise ConfigError(f"Unknown LLM task: {task}")
    llm = load_llm_config()
    mapping = llm.production.get(task) if app_env() == "production" else llm.tasks.get(task)
    if not mapping:
        source = "production" if app_env() == "production" else "tasks"
        raise ConfigError(f"llm.yaml {source} is missing task {task}")
    provider_name = str(mapping.get("provider") or "").strip()
    model_id = str(mapping.get("model_id") or "").strip()
    if not provider_name or not model_id:
        raise ConfigError(f"llm.yaml task {task} needs provider and model_id")
    if app_env() == "production" and provider_name != "openai":
        raise ConfigError(f"APP_ENV=production requires openai for task {task}")
    provider = llm.providers.get(provider_name)
    if provider is None:
        raise ConfigError(f"Unknown LLM provider: {provider_name}")
    fallback = llm.fallback.get(task) or {}
    return LlmTaskConfig(
        task=task,
        reasoning_effort=mapping.get("reasoning_effort"),
        provider=provider.name,
        client=provider.client,
        model_id=model_id,
        api_key_env=provider.api_key_env,
        base_url=provider.base_url,
        timeout_seconds=llm.timeout_seconds,
        max_retries=llm.max_retries,
        retry_backoff_seconds=llm.retry_backoff_seconds,
        fallback_provider=fallback.get("provider"),
        fallback_model_id=fallback.get("model_id"),
    )


def component_settings(name: str) -> dict[str, Any]:
    """Load settings for a named component."""
    return _read_yaml(config_dir() / f"{name}.yaml")


TModel = TypeVar("TModel", bound=BaseModel)


def _load_component(name: str, model: type[TModel]) -> TModel:
    try:
        return model.model_validate(component_settings(name))
    except ValidationError as error:
        raise ConfigError(f"Invalid {name}.yaml: {error}") from error


def load_agent_config() -> AgentConfig:
    """Load conversation history, tool, and deadline settings from `agent.yaml`."""
    return _load_component("agent", AgentConfig)


def load_guardrails_config() -> GuardrailsConfig:
    """Load caller and spoken-output checks from `guardrails.yaml`."""
    return _load_component("guardrails", GuardrailsConfig)


def load_voice_config() -> VoiceConfig:
    """Load local speech and delivery settings from `voice.yaml`."""
    return _load_component("voice", VoiceConfig)


def load_api_config() -> ApiConfig:
    """Load the API bind address and limits from `api.yaml`."""
    return _load_component("api", ApiConfig)


def load_worker_config() -> WorkerConfig:
    """Load job polling settings from `worker.yaml`."""
    return _load_component("worker", WorkerConfig)


def load_generation_config(task_name: str = "generation") -> GenerationConfig:
    """Load the resolved generation task and knobs from `generation.yaml`."""
    data = _read_yaml(config_dir() / "generation.yaml")
    if task_name == "agent":
        agent = load_agent_config()
        data["temperature"] = agent.temperature
        data["max_tokens"] = agent.max_tokens
        data["history_turns"] = agent.history_turns
    task = resolve_llm_task(task_name)
    return GenerationConfig(
        reasoning_effort=task.reasoning_effort,
        provider=task.provider,
        client=task.client,
        model_id=task.model_id,
        base_url=task.base_url,
        api_key_env=task.api_key_env,
        temperature=float(data["temperature"]),
        max_tokens=int(data["max_tokens"]),
        history_turns=int(data["history_turns"]),
        refusal_text=str(data["refusal_text"]),
        timeout_seconds=task.timeout_seconds,
        max_retries=task.max_retries,
        retry_backoff_seconds=task.retry_backoff_seconds,
        fallback_provider=task.fallback_provider,
        fallback_model_id=task.fallback_model_id,
    )


def require_generation_runtime(config: GenerationConfig | None = None) -> tuple[GenerationConfig, str]:
    """Return generation config and API key, or raise if a real LLM call cannot run."""
    load_environment()
    generation = config or load_generation_config()
    if not generation.model_id:
        raise ConfigError("llm.yaml generation model_id is required for a real answer LLM call")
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
    judge = resolve_llm_task("eval")
    golden = data["golden"]
    columns = golden["columns"]
    try:
        return _build_evals_config(data, judge, golden, columns)
    except ValidationError as error:
        raise ConfigError(f"Invalid evals.yaml: {error}") from error


def _build_evals_config(
    data: dict[str, Any], judge: LlmTaskConfig, golden: dict[str, Any], columns: dict[str, Any]
) -> EvalsConfig:
    return EvalsConfig(
        gemini_requests_per_minute=int(data.get("gemini_requests_per_minute", 12)),
        judge=JudgeConfig(
            reasoning_effort=judge.reasoning_effort,
            provider=judge.provider,
            client=judge.client,
            model_id=judge.model_id,
            api_key_env=judge.api_key_env,
            api_base_url=judge.base_url,
            timeout_seconds=judge.timeout_seconds,
            max_retries=judge.max_retries,
            retry_backoff_seconds=judge.retry_backoff_seconds,
            fallback_provider=judge.fallback_provider,
            fallback_model_id=judge.fallback_model_id,
        ),
        split=str(data["split"]),
        metrics=list(data["metrics"]),
        generation_metrics=list(data.get("generation_metrics") or []),
        thresholds=data.get("thresholds") or {},
        geval_correctness=data.get("geval_correctness"),
        generation_eval=data.get("generation_eval") or {},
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
            ),
            crawl_path=str(golden["crawl_path"]),
            crawl_markdown_field=str(golden.get("crawl_markdown_field") or "raw_markdown"),
            manifest_path=str(golden.get("manifest_path") or "evals/golden/MANIFEST.json"),
        ),
    )
