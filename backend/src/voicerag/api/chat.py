"""Live chats in memory, and a stream that settles history only after delivery."""
from __future__ import annotations

from collections.abc import AsyncIterator, Awaitable, Callable
from time import monotonic
from uuid import uuid4

import anyio
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from voicerag.agent.conversation import Conversation
from voicerag.api.errors import ApiError
from voicerag.api.schemas import ChatAnswerEvent, ChatErrorEvent, ChatStatusEvent
from voicerag.core.config import ApiConfig


class LiveChat:
    """One conversation and whether a request is using it."""

    def __init__(self, conversation: Conversation):
        self.conversation = conversation
        self.busy = False
        self.last_used = monotonic()


class ChatStore:
    """Conversations keyed by tenant and id, so one tenant cannot reach another's."""

    def __init__(self, config: ApiConfig, open_conversation: Callable[[str], Conversation]):
        self.config = config
        self.open_conversation = open_conversation
        self.chats: dict[tuple[str, str], LiveChat] = {}

    async def claim(self, tenant_id: str, conversation_id: str | None) -> tuple[str, LiveChat]:
        """Reserve a new or existing conversation for one request."""
        await self._evict_idle()
        if conversation_id is None:
            if len(self.chats) >= self.config.max_conversations:
                raise ApiError(503, "conversation_limit", "Too many open conversations. Try again later.")
            conversation_id = uuid4().hex
            chat = LiveChat(self.open_conversation(tenant_id))
            self.chats[tenant_id, conversation_id] = chat
        else:
            chat = self.chats.get((tenant_id, conversation_id))
            if chat is None:
                raise ApiError(404, "conversation_not_found", "No open conversation has that id.")
            if chat.busy:
                raise ApiError(409, "conversation_busy", "That conversation is still answering.")
        chat.busy = True
        return conversation_id, chat

    def release(self, chat: LiveChat) -> None:
        chat.busy = False
        chat.last_used = monotonic()

    async def _evict_idle(self) -> None:
        cutoff = monotonic() - self.config.conversation_idle_seconds
        idle = [key for key, chat in self.chats.items() if not chat.busy and chat.last_used <= cutoff]
        for chat in [self.chats.pop(key) for key in idle]:
            await chat.conversation.close()

    async def close(self) -> None:
        chats, self.chats = list(self.chats.values()), {}
        for chat in chats:
            await chat.conversation.close()


def _event(name: str, body: BaseModel) -> str:
    return f"event: {name}\ndata: {body.model_dump_json()}\n\n"


async def chat_events(chat: LiveChat, conversation_id: str, message: str) -> AsyncIterator[str]:
    """Send a status, then the whole checked reply."""
    yield _event("status", ChatStatusEvent(conversation_id=conversation_id))
    turn = await chat.conversation.respond(message)
    if turn is None:
        yield _event(
            "error",
            ChatErrorEvent(conversation_id=conversation_id, code="interrupted", message="The reply was stopped."),
        )
        return
    yield _event(
        "answer",
        ChatAnswerEvent(
            conversation_id=conversation_id, turn_id=turn.turn_id, reply=turn.reply, outcome=turn.outcome
        ),
    )
    # Reached only after the server has taken the answer, so unsent replies stay out of history.
    chat.conversation.mark_delivered(turn.turn_id)


class ChatStream(StreamingResponse):
    """Always release the conversation, including when the client goes away."""

    def __init__(self, content: AsyncIterator[str], on_close: Callable[[], Awaitable[None]]):
        super().__init__(content, media_type="text/event-stream", headers={"Cache-Control": "no-cache"})
        self.on_close = on_close

    async def __call__(self, scope, receive, send):
        try:
            await super().__call__(scope, receive, send)
        finally:
            with anyio.CancelScope(shield=True):
                await self.on_close()
