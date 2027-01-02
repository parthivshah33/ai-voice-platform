"""Public routes for the website widget. The tenant id comes from the snippet and holds no secret."""
from __future__ import annotations

import re

from fastapi import APIRouter, Request

from voicerag.api.auth import client_ip
from voicerag.api.errors import ApiError
from voicerag.api.schemas import (
    VoiceOfferRequest,
    VoiceOfferResponse,
    VoicePatchRequest,
    VoicePatchResponse,
    WidgetResponse,
)
from voicerag.core.config import TenantConfig, load_tenant_config, tenant_path
from voicerag.core.models import TENANT_ID_PATTERN

router = APIRouter(prefix="/v1/widget")


def _tenant(request: Request, tenant_id: str) -> TenantConfig:
    """Return the tenant for a visitor, limited per tenant and visitor address."""
    if not re.fullmatch(TENANT_ID_PATTERN, tenant_id) or not tenant_path(tenant_id).exists():
        raise ApiError(404, "widget_not_found", "No business uses that widget id.")
    request.app.state.services.limiter.check(f"widget:{tenant_id}:{client_ip(request)}")
    return load_tenant_config(tenant_id)


@router.get("/{tenant_id}")
def widget(tenant_id: str, request: Request) -> WidgetResponse:
    tenant = _tenant(request, tenant_id)
    return WidgetResponse(
        tenant_id=tenant.tenant_id,
        display_name=tenant.display_name,
        site_url=tenant.site_url,
        ice_servers=request.app.state.services.ice_servers,
    )


@router.post("/{tenant_id}/voice/offer")
async def offer(tenant_id: str, body: VoiceOfferRequest, request: Request) -> VoiceOfferResponse:
    tenant = _tenant(request, tenant_id)
    return await request.app.state.services.calls.offer(tenant.tenant_id, body)


@router.patch("/{tenant_id}/voice/offer")
async def add_candidates(tenant_id: str, body: VoicePatchRequest, request: Request) -> VoicePatchResponse:
    tenant = _tenant(request, tenant_id)
    await request.app.state.services.calls.patch(tenant.tenant_id, body)
    return VoicePatchResponse()
