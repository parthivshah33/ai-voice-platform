"""WebRTC signalling over the Phase 4 call pipeline, with each connection owned by a tenant."""
from __future__ import annotations

import asyncio
import logging
import os
from collections.abc import Callable
from contextlib import suppress
from time import monotonic

from voicerag.api.errors import ApiError
from voicerag.api.schemas import VoiceOfferRequest, VoiceOfferResponse, VoicePatchRequest
from voicerag.core.config import ApiConfig, IceServerConfig
from voicerag.rag.pipeline import RagSession

logger = logging.getLogger(__name__)
# How often a call is checked for a browser that has gone.
_WATCH_SECONDS = 0.5
# How long a hung-up call gets to finish before its task is cancelled.
_HANGUP_SECONDS = 5


def _unknown_connection() -> ApiError:
    return ApiError(404, "connection_not_found", "No voice connection has that id.")


class VoiceCalls:
    """Track live calls, their owners and the call limit."""

    def __init__(
        self,
        config: ApiConfig,
        open_session: Callable[[str], RagSession],
        *,
        run_call=None,
        speech_key: str | None = None,
        ice_servers: list[IceServerConfig] | None = None,
    ):
        self.config = config
        self.open_session = open_session
        self.run_call = run_call
        self.speech_key = speech_key
        self.ice_servers = ice_servers or []
        self.handler = None
        # pc_id -> (tenant_id, connection). A restarted connection gets a second id.
        self.owners: dict[str, tuple[str, object]] = {}
        self.tasks: set[asyncio.Task] = set()
        self.starting = 0

    def _ready(self):
        """Import Pipecat on the first call, so text-only installs can run the API."""
        if self.speech_key is None:
            self.speech_key = os.getenv("DEEPGRAM_API_KEY", "").strip()
        unavailable = ApiError(503, "voice_unavailable", "Voice is not configured on this server.")
        if not self.speech_key:
            raise unavailable
        if self.handler is None:
            try:
                from loguru import logger as pipecat_logger

                # Pipecat debug logs include what callers say.
                pipecat_logger.disable("pipecat")
                from pipecat.transports.smallwebrtc.connection import IceServer
                from pipecat.transports.smallwebrtc.request_handler import SmallWebRTCRequestHandler

                if self.run_call is None:
                    from voicerag.voice.pipeline import run_call

                    self.run_call = run_call
            except ImportError as error:
                logger.warning("Voice dependencies are missing: %s", error)
                raise unavailable from error
            self.handler = SmallWebRTCRequestHandler(
                ice_servers=[IceServer(**server.model_dump()) for server in self.ice_servers]
            )
        return self.handler

    async def offer(self, tenant_id: str, body: VoiceOfferRequest) -> VoiceOfferResponse:
        """Answer a new offer, or renegotiate a connection this tenant owns."""
        if body.pc_id is not None:
            owner = self.owners.get(body.pc_id)
            if owner is None or owner[0] != tenant_id:
                raise _unknown_connection()
        handler = self._ready()
        from pipecat.transports.smallwebrtc.request_handler import SmallWebRTCRequest

        request = SmallWebRTCRequest(sdp=body.sdp, type=body.type, pc_id=body.pc_id, restart_pc=body.restart_pc)
        if body.pc_id is not None:
            return await self._renegotiate(tenant_id, request)
        if self._full() and self.tasks:
            # A caller who has just hung up frees the line within a moment.
            await asyncio.wait(
                set(self.tasks), timeout=self.config.voice_busy_wait_seconds, return_when=asyncio.FIRST_COMPLETED
            )
        # No await between this check and `starting`, so two offers cannot take one line.
        if self._full():
            raise ApiError(503, "voice_busy", "All voice lines are busy. Try again later.")
        session = self.open_session(tenant_id)

        async def start(connection):
            self.owners[connection.pc_id] = (tenant_id, connection)
            task = asyncio.create_task(self._run(connection, session))
            self.tasks.add(task)
            task.add_done_callback(self.tasks.discard)

        self.starting += 1
        try:
            return await self._answer(request, start)
        finally:
            self.starting -= 1

    def _full(self) -> bool:
        return len(self.tasks) + self.starting >= self.config.max_voice_calls

    async def _answer(self, request, callback) -> VoiceOfferResponse:
        try:
            answer = await self.handler.handle_web_request(request, callback)
        except Exception as error:
            logger.warning("Voice offer failed: %s", type(error).__name__)
            raise ApiError(422, "invalid_offer", "The WebRTC offer could not be answered.") from error
        return VoiceOfferResponse.model_validate(answer)

    async def _renegotiate(self, tenant_id: str, request) -> VoiceOfferResponse:
        connection = self.owners[request.pc_id][1]
        replaced = []

        async def refuse(new_connection):
            # Pipecat opens a new connection for a closed id. That would skip the call limit.
            replaced.append(new_connection)

        answer = await self._answer(request, refuse)
        if replaced:
            await replaced[0].disconnect()
            raise _unknown_connection()
        self.owners[answer.pc_id] = (tenant_id, connection)
        return answer

    async def _run(self, connection, session: RagSession) -> None:
        watch = asyncio.create_task(self._watch(connection, asyncio.current_task()))
        try:
            await self.run_call(connection, session, self.speech_key)
        except Exception as error:
            logger.warning("Voice call failed: %s", type(error).__name__)
        finally:
            watch.cancel()
            for pc_id, (_, owned) in list(self.owners.items()):
                if owned is connection:
                    del self.owners[pc_id]
            await connection.disconnect()

    async def _watch(self, connection, call: asyncio.Task) -> None:
        """Hang up a browser that never connects or has stopped answering, so its line frees up."""
        connected, last_seen = False, monotonic()
        while True:
            await asyncio.sleep(_WATCH_SECONDS)
            if connection.is_connected():
                connected, last_seen = True, monotonic()
                continue
            limit = self.config.voice_silence_seconds if connected else self.config.voice_connect_seconds
            if monotonic() - last_seen >= limit:
                break
        logger.info("Hanging up a %s voice call", "silent" if connected else "never connected")
        with suppress(Exception):
            await connection.disconnect()
        await asyncio.wait({call}, timeout=_HANGUP_SECONDS)
        call.cancel()

    async def patch(self, tenant_id: str, body: VoicePatchRequest) -> None:
        """Add ICE candidates to a connection this tenant owns."""
        owner = self.owners.get(body.pc_id)
        if owner is None or owner[0] != tenant_id:
            raise _unknown_connection()
        from pipecat.transports.smallwebrtc.request_handler import IceCandidate, SmallWebRTCPatchRequest

        request = SmallWebRTCPatchRequest(
            pc_id=body.pc_id,
            candidates=[IceCandidate(**candidate.model_dump()) for candidate in body.candidates],
        )
        try:
            await self.handler.handle_patch_request(request)
        except (AssertionError, IndexError, ValueError) as error:
            raise ApiError(422, "invalid_candidate", "An ICE candidate could not be read.") from error

    async def close(self) -> None:
        tasks = list(self.tasks)
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        if self.handler:
            await self.handler.close()
