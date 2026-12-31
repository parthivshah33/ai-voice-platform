"""One independent conversation. Only the active turn owns delivery and state."""
import asyncio
import logging
import re
from collections import deque
from dataclasses import dataclass, field
from time import perf_counter
from uuid import uuid4

from voicerag.agent.guardrails import blocked, preserves_intent
from voicerag.agent.runtime import route
from voicerag.core.config import component_settings, load_generation_config
from voicerag.core.models import RetrievalResult
from voicerag.core.speakable import speakable_text

logger = logging.getLogger(__name__)


@dataclass
class Segment:
    turn_id: str
    number: int
    text: str
    pace: str = "normal"


@dataclass
class Record:
    question: str
    turn_id: str = field(default_factory=lambda: str(uuid4()))
    route: str = "direct"
    outcome: str = "direct"
    rewritten: str = ""
    sources: list[str] = field(default_factory=list)
    result: RetrievalResult | None = None
    attempts: list[str] = field(default_factory=list)
    usage: list[dict] = field(default_factory=list)
    timings: dict = field(default_factory=dict)
    started: float = field(default_factory=perf_counter)
    reply: str = ""
    pace: str = "normal"
    segments: list[Segment] = field(default_factory=list)
    confirmed: int = 0
    delivered: int = 0
    ran_router: bool = False
    searches: int = 0
    generations: int = 0
    fallback: str = ""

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
    """Bind one server-selected tenant to one caller's evidence and transcript."""

    def __init__(self, rag, router=route, *, require_playback=False):
        self.rag = rag
        self.router = router
        self.config = component_settings("agent")
        self.rules = component_settings("guardrails")
        self.refusal = load_generation_config().refusal_text
        self.history = deque(maxlen=self.config["history_turns"])
        self.evidence = deque(maxlen=self.config["max_evidence_records"])
        self.require_playback = require_playback
        self.live = self.last = self.task = self.replay = None
        self.closed = False

    def wording(self, kind):
        return self.config["replies"][kind].format(display_name=self.rag.tenant.display_name)

    def _settle(self, turn, interrupted=False):
        if self.live is not turn:
            return
        self.live = None
        self.task = None
        self.replay = None
        count = turn.confirmed
        turn.timings["confirmed_segments"] = count
        if not interrupted and not self.require_playback and turn.delivered == len(turn.segments):
            count = turn.delivered
            if count > turn.confirmed:
                turn.timings["estimated_segments"] = count
        heard = " ".join(segment.text for segment in turn.segments[:count])
        if turn.outcome != "blocked":
            messages = [{"role": "user", "content": turn.question}]
            if heard:
                messages.append({"role": "assistant", "content": heard})
            self.history.append(messages)
        if heard and turn.outcome == "answered" and turn.sources and turn.result is not None:
            self.replay = (heard, turn.result, turn.sources)
            if turn.route != "replay":
                self.evidence.append((turn.turn_id, turn.result, heard, turn.rewritten))
        turn.stamp("settled")
        logger.info(
            "route=%s attempts=%s outcome=%s sources=%s ms=%s usage=%s "
            "searches=%d generations=%d fallback=%s interrupted=%s",
            turn.route, turn.attempts, turn.outcome, turn.sources, turn.timings, turn.usage,
            turn.searches, turn.generations, turn.fallback, interrupted,
        )

    def mark_delivered(self, turn_id, segment, *, confirmed=False):
        turn = self.live
        if not turn or turn.turn_id != turn_id or segment != turn.delivered or segment >= len(turn.segments):
            return
        turn.delivered += 1
        if confirmed:
            self.mark_played(turn_id, segment)
        if turn.delivered == len(turn.segments) and not self.require_playback:
            self._settle(turn)

    def mark_played(self, turn_id, segment):
        turn = self.live
        if turn and turn.turn_id == turn_id and segment == turn.confirmed < turn.delivered:
            turn.confirmed += 1
            if turn.confirmed == len(turn.segments):
                self._settle(turn)

    async def interrupt(self, turn_id=None):
        turn, task = self.live, self.task
        if not turn or (turn_id is not None and turn.turn_id != turn_id):
            return
        self._settle(turn, interrupted=True)
        if task and not task.done():
            task.cancel()
            task.add_done_callback(_discard_cancelled)
            await asyncio.wait({task}, timeout=self.config["cancel_grace_seconds"])

    async def close(self):
        self.closed = True
        await self.interrupt()
        self.history.clear()
        self.evidence.clear()
        self.last = self.replay = None

    async def _generate(self, turn):
        if self.live is not turn:
            raise asyncio.CancelledError
        turn.generations += 1
        async with asyncio.timeout(self.config["generation_seconds"]):
            outcome, text, ids = await self.rag.decide(turn.rewritten, turn.result, usage=turn.add_usage)
        turn.stamp("approved")
        if outcome == "answered" and (not ids or not text):
            raise ValueError("Missing grounded result")
        turn.outcome = outcome
        turn.sources = ids
        return text or (self.refusal if outcome in {"refused", "invalid"} else self.wording("decline_policy"))

    async def _execute(self, turn):
        if blocked(turn.question, self.rules):
            turn.outcome = "blocked"
            return self.wording("decline_unsafe")
        if not turn.question.strip():
            return self.wording("repeat")
        history = [msg.copy() for exchange in self.history for msg in exchange]
        evidence = [{"evidence_id": ref, "question": rewrite, "answer": answer,
                     "passages": [hit.chunk.text for hit in result.chunks]}
                    for ref, result, answer, rewrite in self.evidence]
        turn.ran_router = True
        async with asyncio.timeout(self.config["routing_seconds"]):
            action = await self.router(self.rag.tenant, turn.question, history, evidence,
                                       turn.turn_id, self.rules["rules"], turn.add_usage)
        if self.live is not turn:
            raise asyncio.CancelledError
        turn.stamp("routed")
        turn.route = action.route
        turn.attempts.append(action.route)
        if action.route == "direct":
            if action.kind.startswith("decline_"):
                turn.outcome = "declined"
            elif action.kind == "clarify":
                turn.outcome = "clarified"
            if action.kind not in self.config["replies"]:
                turn.outcome = "no_route"
                return self.wording("clarify")
            return self.wording(action.kind)
        if action.route == "replay":
            if not self.replay:
                return self.wording("nothing_to_repeat")
            text, turn.result, turn.sources = self.replay
            turn.pace = action.pace
            turn.outcome = "answered"
            return text

        turn.rewritten = action.question
        if blocked(action.question, self.rules):
            turn.outcome = "blocked"
            return self.wording("decline_unsafe")
        if not preserves_intent(turn.question, action.question):
            turn.outcome = "clarified"
            return self.wording("clarify")
        if action.route == "reuse":
            turn.result = next((item[1] for item in self.evidence if item[0] == action.evidence_id), None)
            if turn.result:
                reply = await self._generate(turn)
                if turn.outcome != "refused":
                    return reply
                turn.fallback = "insufficient"
            else:
                turn.fallback = "expired"
            turn.attempts.append("search")
            turn.route = "search"
        if turn.route != "search" or self.live is not turn:
            return self.wording("clarify")
        turn.searches += 1
        turn.stamp("search_start")
        async with asyncio.timeout(self.config["search_seconds"]):
            turn.result = await self.rag.search(turn.rewritten)
        turn.stamp("search_end")
        if self.live is not turn:
            raise asyncio.CancelledError
        return await self._generate(turn)

    async def respond(self, text, *, turn_start=None, measurements=None):
        """Yield approved text once. A transport must report delivery separately."""
        await self.interrupt()
        if self.closed:
            return
        turn = self.live = self.last = Record(text)
        if turn_start is not None:
            turn.started = turn_start
        if measurements:
            turn.timings.update(measurements)
        self.task = asyncio.create_task(self._execute(turn))
        try:
            # Stop waiting at the deadline even when a provider delays cancellation.
            remaining = self.config["turn_seconds"] - (perf_counter() - turn.started)
            done, _ = await asyncio.wait({self.task}, timeout=remaining)
            if not done:
                if self.live is not turn:
                    return
                self.task.cancel()
                self.task.add_done_callback(_discard_cancelled)
                self.task = None
                raise TimeoutError
            reply = done.pop().result()
        except asyncio.CancelledError:
            if self.live is not turn:
                return
            await self.interrupt(turn.turn_id)
            raise
        except Exception as error:
            logger.warning("Turn failed: %s", type(error).__name__)
            turn.outcome = "timeout" if isinstance(error, TimeoutError) else "failed"
            reply = self.wording("recovery")
        if self.live is not turn:
            return
        reply = speakable_text(reply)
        if not reply or re.search(self.rules["output_pattern"], reply):
            reply = self.wording("decline_unsafe")
            turn.outcome = "declined"
            turn.sources.clear()
        turn.reply = reply
        turn.stamp("first_segment")
        turn.segments = [Segment(turn.turn_id, i, s, turn.pace)
                         for i, s in enumerate(re.split(r"(?<=[.!?])\s+", reply))]
        for segment in turn.segments:
            if self.live is not turn:
                return
            yield segment

    async def chat(self, question: str) -> Record:
        """Consume a text turn with immediate confirmation."""
        async for segment in self.respond(question):
            self.mark_delivered(segment.turn_id, segment.number, confirmed=True)
        return self.last
