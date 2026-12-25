"""Shared data contracts used by ingestion and later pipeline stages."""
from typing import NewType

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
