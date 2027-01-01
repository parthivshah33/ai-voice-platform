"""WebRTC offer and ICE candidates. Call this from a server, never with a key in a browser."""
from __future__ import annotations

from fastapi import APIRouter, Depends, Request

from voicerag.api.auth import require_tenant
from voicerag.api.schemas import VoiceOfferRequest, VoiceOfferResponse, VoicePatchRequest, VoicePatchResponse
from voicerag.core.models import ApiKeyRecord

router = APIRouter(prefix="/v1/voice")


@router.post("/offer")
async def offer(
    body: VoiceOfferRequest, request: Request, key: ApiKeyRecord = Depends(require_tenant)
) -> VoiceOfferResponse:
    return await request.app.state.services.calls.offer(key.tenant_id, body)


@router.patch("/offer")
async def add_candidates(
    body: VoicePatchRequest, request: Request, key: ApiKeyRecord = Depends(require_tenant)
) -> VoicePatchResponse:
    await request.app.state.services.calls.patch(key.tenant_id, body)
    return VoicePatchResponse()
