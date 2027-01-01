"""Shared resources live for the application. Evidence belongs to the caller."""
from collections.abc import AsyncIterator, Callable
from contextlib import contextmanager
from functools import partial
from typing import Any

from pydantic import BaseModel, ConfigDict

from voicerag.core.config import TenantConfig
from voicerag.core.models import RetrievalResult
from voicerag.generation.answer import answer, validate_context
from voicerag.infra.local_search import local_search
from voicerag.retrieval.retrieve import retrieve


class RagResponse(BaseModel):
    """One retrieve-first answer stream and the passages that produced it."""

    model_config = ConfigDict(arbitrary_types_allowed=True)

    retrieval: RetrievalResult
    tokens: AsyncIterator[str]


class RagSession(BaseModel):
    """Tenant-bound retrieval and standalone answer helpers."""

    model_config = ConfigDict(frozen=True, arbitrary_types_allowed=True)

    tenant: TenantConfig
    retrieve_fn: Callable[..., Any] = retrieve
    answer_fn: Callable[..., Any] = answer

    async def search(self, query: str) -> RetrievalResult:
        result = await self.retrieve_fn(self.tenant.tenant_id, query)
        validate_context(self.tenant.tenant_id, result)
        return result

    def answer(self, query: str, context: RetrievalResult) -> AsyncIterator[str]:
        return self.answer_fn(self.tenant.tenant_id, query, context, [], tenant=self.tenant)

    async def ask(self, query: str) -> RagResponse:
        result = await self.search(query)
        return RagResponse(retrieval=result, tokens=self.answer(query, result))


def bound_session(tenant: TenantConfig, client, embedder) -> RagSession:
    """A tenant session over an already-open client and embedder."""
    return RagSession(tenant=tenant, retrieve_fn=partial(retrieve, client=client, embedder=embedder))


@contextmanager
def local_session(tenant: TenantConfig):
    """Share the warmed client and embedder across sessions of one tenant."""
    with local_search() as (client, embedder):
        yield bound_session(tenant, client, embedder)
