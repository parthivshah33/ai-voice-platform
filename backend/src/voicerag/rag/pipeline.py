"""Shared resources live for the application. Evidence belongs to the caller."""
from collections.abc import AsyncIterator, Callable
from contextlib import contextmanager
from dataclasses import dataclass
from functools import partial

from voicerag.core.config import TenantConfig
from voicerag.core.models import RetrievalResult
from voicerag.generation.answer import answer, validate_context
from voicerag.generation.decision import decide
from voicerag.infra.local_search import local_search
from voicerag.retrieval.retrieve import retrieve


@dataclass
class RagResponse:
    retrieval: RetrievalResult
    tokens: AsyncIterator[str]

    async def text(self) -> str:
        """Consume the response once."""
        return "".join([piece async for piece in self.tokens])


@dataclass(frozen=True)
class RagSession:
    tenant: TenantConfig
    retrieve_fn: Callable = retrieve
    answer_fn: Callable = answer
    decide_fn: Callable = decide

    async def search(self, query: str) -> RetrievalResult:
        result = await self.retrieve_fn(self.tenant.tenant_id, query)
        validate_context(self.tenant.tenant_id, result)
        return result

    def answer(self, query: str, context: RetrievalResult) -> AsyncIterator[str]:
        return self.answer_fn(self.tenant.tenant_id, query, context, [], tenant=self.tenant)

    async def decide(self, query: str, context: RetrievalResult, **kwargs):
        validate_context(self.tenant.tenant_id, context)
        return await self.decide_fn(self.tenant, query, context, **kwargs)

    async def ask(self, query: str) -> RagResponse:
        result = await self.search(query)
        return RagResponse(result, self.answer(query, result))


@contextmanager
def local_session(tenant: TenantConfig):
    """Share the warmed client and embedder across sessions of one tenant."""
    with local_search() as (client, embedder):
        yield RagSession(tenant, partial(retrieve, client=client, embedder=embedder))
