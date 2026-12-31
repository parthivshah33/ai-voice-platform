"""Stream a grounded answer from already retrieved tenant context."""
from __future__ import annotations

from collections.abc import AsyncIterator

from voicerag.core.config import GenerationConfig, TenantConfig, load_generation_config, load_tenant_config
from voicerag.core.models import RetrievalResult, TenantId, Turn
from voicerag.generation.history import trim_history
from voicerag.generation.llm import TokenStreamer, default_streamer
from voicerag.generation.prompts import build_messages
from voicerag.generation.speakable import SpeakableBuffer


def validate_context(tenant_id: str, context: RetrievalResult, tenant: TenantConfig | None = None) -> None:
    """Reject mixed evidence even when a caller bypasses retrieval."""
    if tenant and tenant.tenant_id != tenant_id:
        raise ValueError("Tenant configuration mismatch")
    if any(hit.chunk.tenant_id != tenant_id for hit in context.chunks):
        raise ValueError("Passage tenant mismatch")


async def answer(
    tenant_id: TenantId | str,
    query: str,
    context: RetrievalResult,
    history: list[Turn],
    *,
    config: GenerationConfig | None = None,
    streamer: TokenStreamer | None = None,
    tenant: TenantConfig | None = None,
) -> AsyncIterator[str]:
    """Yield speakable answer chunks. Skip the LLM when retrieval is not confident."""
    validate_context(tenant_id, context, tenant)
    generation = config or load_generation_config()
    if not context.is_confident:
        yield generation.refusal_text
        return

    tenant_config = tenant or load_tenant_config(str(tenant_id))
    trimmed = trim_history(history, generation.history_turns)
    messages = build_messages(
        tenant_config,
        query,
        context,
        trimmed,
        refusal_text=generation.refusal_text,
        history_turns=generation.history_turns,
    )
    active = streamer or default_streamer(generation)
    stream = active.stream(messages)
    buffer = SpeakableBuffer()
    try:
        async for delta in stream:
            cleaned = buffer.push(delta)
            if cleaned:
                yield cleaned
        tail = buffer.flush()
        if tail:
            yield tail
    finally:
        aclose = getattr(stream, "aclose", None)
        if aclose is not None:
            await aclose()
