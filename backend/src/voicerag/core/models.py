"""Shared data contracts used by ingestion and later pipeline stages."""
from datetime import datetime, timezone
from typing import Annotated, Literal, NewType

from pydantic import AfterValidator, BaseModel, BeforeValidator, ConfigDict, Field, StringConstraints, field_validator

TenantId = NewType("TenantId", str)


def _as_utc(value: datetime) -> datetime:
    # SQLite drops the timezone. Every stored time is UTC.
    return value if value.tzinfo else value.replace(tzinfo=timezone.utc)


def _with_scheme(value):
    # People type "acme.com". Assume HTTPS when no scheme is given.
    if isinstance(value, str) and value.strip() and "://" not in value:
        return f"https://{value.strip()}"
    return value


UtcDatetime = Annotated[datetime, AfterValidator(_as_utc)]
JobStatus = Literal["queued", "running", "succeeded", "failed"]
JobStage = Literal["crawling", "indexing"]

# A tenant id becomes a file and folder name, so keep it a plain slug.
TENANT_ID_PATTERN = r"^[a-z0-9][a-z0-9_-]{0,62}$"
WINDOWS_RESERVED_NAMES = frozenset(
    {"con", "prn", "aux", "nul", *(f"com{n}" for n in range(10)), *(f"lpt{n}" for n in range(10))}
)
Url = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2048)]
TypedUrl = Annotated[Url, BeforeValidator(_with_scheme)]
PolicyLine = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]
Email = Annotated[
    str,
    StringConstraints(strip_whitespace=True, to_lower=True, max_length=254, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$"),
]
Password = Annotated[str, StringConstraints(min_length=10, max_length=200)]


class Chunk(BaseModel):
    """One searchable passage from a tenant page."""

    chunk_id: str
    tenant_id: str
    source_type: str
    url: str
    title: str
    headings: dict[str, str] = Field(default_factory=dict)
    context: str
    text: str
    tokens: int
    chunk_index: int


class ScoredChunk(BaseModel):
    """One retrieved chunk and its similarity score."""

    chunk: Chunk
    score: float


class RetrievalResult(BaseModel):
    """Top-k tenant chunks for one query, plus the confidence gate."""

    query: str
    chunks: list[ScoredChunk]
    is_confident: bool


class Turn(BaseModel):
    """One caller-owned chat turn."""

    role: Literal["user", "assistant"]
    text: str


class CreateTenantRequest(BaseModel):
    """Settings for a new tenant. Only an admin may send this."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    tenant_id: str = Field(pattern=TENANT_ID_PATTERN)
    display_name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
    site_url: Url
    company_summary: Annotated[str, StringConstraints(max_length=2000)] | None = None
    seed_urls: list[Url] = Field(default_factory=list, max_length=20)
    policy_lines: list[PolicyLine] = Field(min_length=1, max_length=20)

    @field_validator("tenant_id")
    @classmethod
    def _not_reserved(cls, value: str) -> str:
        if value in WINDOWS_RESERVED_NAMES:
            raise ValueError("tenant_id is a reserved file name")
        return value


class AddSourceRequest(BaseModel):
    """One more seed URL for the caller's tenant."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    url: Url


class IngestionSummary(BaseModel):
    """What one ingestion run wrote."""

    model_config = ConfigDict(frozen=True)

    tenant_id: str
    provider: str
    model_id: str
    collection: str
    pages: int
    chunks: int
    points: int
    chunk_path: str
    crawl_path: str | None = None


class ApiKeyRecord(BaseModel):
    """A stored key without its secret or hash."""

    model_config = ConfigDict(frozen=True, from_attributes=True)

    id: str
    tenant_id: str
    prefix: str
    created_at: UtcDatetime
    revoked_at: UtcDatetime | None = None


class CreatedApiKey(ApiKeyRecord):
    """A new key. The plaintext value exists only here."""

    key: str


class UserRecord(BaseModel):
    """A business login without its password hash."""

    model_config = ConfigDict(frozen=True, from_attributes=True)

    id: str
    tenant_id: str
    email: str
    created_at: UtcDatetime


class SessionToken(BaseModel):
    """A new login session. The plaintext token exists only here."""

    model_config = ConfigDict(frozen=True)

    token: str
    expires_at: UtcDatetime


class IngestionJobRecord(BaseModel):
    """One ingestion job as stored."""

    model_config = ConfigDict(frozen=True, from_attributes=True)

    id: str
    tenant_id: str
    status: JobStatus
    stage: JobStage | None = None
    max_pages: int | None = None
    pages: int | None = None
    chunks: int | None = None
    points: int | None = None
    error: str | None = None
    created_at: UtcDatetime
    started_at: UtcDatetime | None = None
    finished_at: UtcDatetime | None = None
