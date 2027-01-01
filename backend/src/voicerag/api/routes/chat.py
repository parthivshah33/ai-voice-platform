"""Text chat over server-sent events."""
from __future__ import annotations

from fastapi import APIRouter, Depends, Request

from voicerag.api.auth import require_tenant
from voicerag.api.chat import ChatStream, chat_events
from voicerag.api.schemas import ChatRequest
from voicerag.core.models import ApiKeyRecord

router = APIRouter(prefix="/v1")


@router.post("/chat", response_class=ChatStream)
async def chat(body: ChatRequest, request: Request, key: ApiKeyRecord = Depends(require_tenant)):
    chats = request.app.state.services.chats
    conversation_id, live = await chats.claim(key.tenant_id, body.conversation_id)

    async def closed():
        # Does nothing after delivery. Otherwise it drops the unsent reply.
        await live.conversation.interrupt()
        chats.release(live)

    return ChatStream(chat_events(live, conversation_id, body.message), closed)
