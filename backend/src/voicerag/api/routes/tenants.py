"""Admin tenant creation and tenant website URLs."""
from __future__ import annotations

from fastapi import APIRouter, Depends, Request

from voicerag.api.auth import require_admin, require_tenant
from voicerag.api.schemas import (
    AddSourceRequest,
    Caller,
    CreateTenantRequest,
    ReplaceSourcesRequest,
    SourceResponse,
    TenantCreatedResponse,
)
from voicerag.core.config import TenantConfig, add_tenant_source, create_tenant_config, set_tenant_sources
from voicerag.infra.database import create_api_key

router = APIRouter(prefix="/v1")


def _sources(tenant: TenantConfig) -> SourceResponse:
    return SourceResponse(tenant_id=tenant.tenant_id, seed_urls=tenant.seed_urls, allow_hosts=tenant.allow_hosts)


# Plain `def` routes run in a thread, which suits file, DNS and database work.
@router.post("/tenants", status_code=201, dependencies=[Depends(require_admin)])
def create_tenant(body: CreateTenantRequest, request: Request) -> TenantCreatedResponse:
    tenant = create_tenant_config(body)
    created = create_api_key(request.app.state.services.engine, tenant.tenant_id)
    return TenantCreatedResponse(tenant_id=tenant.tenant_id, key_id=created.id, api_key=created.key)


@router.post("/sources", status_code=201)
def add_source(body: AddSourceRequest, request: Request, key: Caller = Depends(require_tenant)) -> SourceResponse:
    limit = request.app.state.services.config.max_sources
    return _sources(add_tenant_source(key.tenant_id, body, limit))


@router.put("/sources")
def replace_sources(
    body: ReplaceSourcesRequest, request: Request, key: Caller = Depends(require_tenant)
) -> SourceResponse:
    limit = request.app.state.services.config.max_sources
    return _sources(set_tenant_sources(key.tenant_id, body.urls, limit))
