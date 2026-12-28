"""Shared data contracts used by ingestion and later pipeline stages."""
from typing import Literal, NewType

from pydantic import BaseModel, Field

TenantId = NewType("TenantId", str)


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
