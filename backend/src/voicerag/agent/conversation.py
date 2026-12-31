"""Shared text and voice turns. Settle history only after delivery."""
import asyncio
import logging
import re
from time import perf_counter
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field

from voicerag.agent.guardrails import blocked, normalize
from voicerag.agent.runtime import AgentRuntime
from voicerag.core.config import load_agent_config, load_guardrails_config
from voicerag.core.models import RetrievalResult
from voicerag.core.speakable import speakable_text
from voicerag.rag.pipeline import RagSession

logger = logging.getLogger(__name__)


class Record(BaseModel):
    """A single buffered reply and the last search from this run, if any."""

    model_config = ConfigDict(validate_assignment=True)

    question: str
    turn_id: str = Field(default_factory=lambda: str(uuid4()))
    outcome: str = "answered"
    result: RetrievalResult | None = None
    searches: int = 0
    reply: str = ""
    usage: list[dict] = Field(default_factory=list)
    timings: dict[str, float] = Field(default_factory=dict)
    started: float = Field(default_factory=perf_counter)

    @property
    def sources(self) -> list[str]:
        """Identify returned passages for diagnostics, independent of speech."""
        if not self.result or not self.result.is_confident:
            return []
        return [hit.chunk.chunk_id for hit in self.result.chunks]

    def stamp(self, event):
        self.timings[event] = round((perf_counter() - self.started) * 1000, 1)

    def add_usage(self, metrics):
        self.usage.append({key: getattr(metrics, key, 0) or 0 for key in
                           ("input_tokens", "output_tokens", "cache_read_tokens")})


def _discard_cancelled(task: asyncio.Task) -> None:
    """Drain late exceptions without ever committing the old response."""
    if not task.cancelled():
        task.exception()


class Conversation:
    """Own one caller's agent, history and currently interruptible reply."""

    def __init__(self, rag: RagSession, *, runtime: AgentRuntime | None = None):
        self.rag = rag
        self.config = load_agent_config()
        self.rules = load_guardrails_config()
        self.runtime = runtime if runtime is not None else AgentRuntime(rag, self.config, self.rules)
        self.live: Record | None = None
        self.task: asyncio.Task[str] | None = None
        self.closed = False

    def _settle(self, turn: Record, *, interrupted: bool) -> None:
        if self.live is not turn:
            return
        self.live = None
        self.task = None
        self.runtime.settle(turn, delivered=not interrupted and turn.outcome == "answered")
        turn.stamp("settled")
        logger.info(
            "outcome=%s searches=%d sources=%s ms=%s usage=%s interrupted=%s",
            turn.outcome, turn.searches, turn.sources, turn.timings, turn.usage, interrupted,
        )

    def mark_delivered(self, turn_id: str) -> None:
        """Commit a complete text reply or a server-delivered audio group once."""
        if self.live and self.live.turn_id == turn_id and self.live.reply:
            self._settle(self.live, interrupted=False)

    async def interrupt(self, turn_id: str | None = None) -> None:
        """Invalidate before awaiting cancellation so late work cannot settle."""
        turn, task = self.live, self.task
        if not turn or (turn_id is not None and turn.turn_id != turn_id):
            return
        self._settle(turn, interrupted=True)
        if task and not task.done():
            await self._cancel(task, turn.turn_id)

    async def _cancel(self, task: asyncio.Task, turn_id: str) -> None:
        cancel = asyncio.create_task(self.runtime.cancel(turn_id))
        task.cancel()
        for work in (task, cancel):
            work.add_done_callback(_discard_cancelled)
        await asyncio.wait({task, cancel}, timeout=self.config.cancel_grace_seconds)

    async def close(self) -> None:
        """Release call state on disconnect or chat reset."""
        if not self.closed:
            self.closed = True
            await self.interrupt()
            self.runtime.close()

    async def _answer(self, turn: Record) -> str:
        replies = self.config.replies
        if not turn.question.strip():
            turn.outcome = "empty"
            return replies.repeat
        if blocked(turn.question, self.rules):
            turn.outcome = "blocked"
            return replies.decline_unsafe

        task = self.task = asyncio.create_task(self.runtime.run(turn))
        remaining = self.config.response_seconds - (perf_counter() - turn.started)
        done, _ = await asyncio.wait({task}, timeout=remaining)
        if self.live is not turn:
            raise asyncio.CancelledError
        if not done:
            self.runtime.settle(turn, delivered=False)
            self.task = None
            await self._cancel(task, turn.turn_id)
            raise TimeoutError
        reply = speakable_text(task.result())
        if not reply:
            raise ValueError("Empty response")
        if len(reply) > self.rules.max_answer_chars or re.search(
            self.rules.output_pattern, normalize(reply)
        ):
            turn.outcome = "declined"
            return replies.decline_unsafe
        return reply

    async def respond(self, text: str, *, turn_start=None, measurements=None) -> Record | None:
        """Return one final reply. Voice reports delivery after the transport finishes."""
        await self.interrupt()
        if self.closed:
            return None
        turn = self.live = Record(question=text)
        if turn_start is not None:
            turn.started = turn_start
        if measurements:
            turn.timings.update(measurements)
        try:
            reply = await self._answer(turn)
        except asyncio.CancelledError:
            if self.live is not turn:
                return None
            await self.interrupt(turn.turn_id)
            raise
        except Exception as error:
            if self.live is not turn:
                return None
            logger.warning("Turn failed: %s", type(error).__name__)
            turn.outcome = "timeout" if isinstance(error, TimeoutError) else "failed"
            reply = self.config.replies.recovery
        if self.live is not turn:
            return None
        turn.reply = reply
        turn.stamp("reply_ready")
        return turn

    async def chat(self, question: str) -> Record:
        """Text clients deliver the whole answer when they receive it."""
        turn = await self.respond(question)
        if turn is None:
            raise asyncio.CancelledError
        self.mark_delivered(turn.turn_id)
        return turn
