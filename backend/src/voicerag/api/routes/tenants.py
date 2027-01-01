"""Admin tenant creation and tenant source additions."""
from __future__ import annotations

from fastapi import APIRouter, Depends, Request

from voicerag.api.auth import require_admin, require_tenant
from voicerag.api.schemas import AddSourceRequest, CreateTenantRequest, SourceResponse, TenantCreatedResponse
from voicerag.core.config import add_tenant_source, create_tenant_config
from voicerag.core.models import ApiKeyRecord
from voicerag.infra.database import create_api_key

router = APIRouter(prefix="/v1")


# Plain `def` routes run in a thread, which suits file, DNS and database work.
@router.post("/tenants", status_code=201, dependencies=[Depends(require_admin)])
def create_tenant(body: CreateTenantRequest, request: Request) -> TenantCreatedResponse:
    tenant = create_tenant_config(body)
    created = create_api_key(request.app.state.services.engine, tenant.tenant_id)
    return TenantCreatedResponse(tenant_id=tenant.tenant_id, key_id=created.id, api_key=created.key)


@router.post("/sources", status_code=201)
def add_source(body: AddSourceRequest, key: ApiKeyRecord = Depends(require_tenant)) -> SourceResponse:
    tenant = add_tenant_source(key.tenant_id, body)
    return SourceResponse(tenant_id=tenant.tenant_id, seed_urls=tenant.seed_urls, allow_hosts=tenant.allow_hosts)
