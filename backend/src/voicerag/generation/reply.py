"""Retrieve tenant context, then stream a grounded answer."""
from __future__ import annotations

from collections.abc import AsyncIterator, Awaitable, Callable

from voicerag.core.models import RetrievalResult, TenantId, Turn
from voicerag.generation.answer import answer
from voicerag.generation.llm import TokenStreamer
from voicerag.retrieval.retrieve import retrieve

RetrieveFn = Callable[..., Awaitable[RetrievalResult]]


async def reply(
    tenant_id: TenantId | str,
    query: str,
    history: list[Turn] | None = None,
    *,
    retrieve_fn: RetrieveFn | None = None,
    streamer: TokenStreamer | None = None,
) -> tuple[RetrievalResult, AsyncIterator[str]]:
    """Run retrieval, then return the result and the answer token stream."""
    finder = retrieve_fn or retrieve
    result = await finder(tenant_id, query)
    tokens = answer(tenant_id, query, result, history or [], streamer=streamer)
    return result, tokens
