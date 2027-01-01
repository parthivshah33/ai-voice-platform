"""Queue ingestion jobs and read their status. The worker runs them."""
from __future__ import annotations

from fastapi import APIRouter, Depends, Request

from voicerag.api.auth import require_tenant
from voicerag.api.errors import ApiError
from voicerag.api.schemas import CreateIngestionRequest, IngestionAcceptedResponse, IngestionJobRecord
from voicerag.core.config import load_ingestion_config
from voicerag.core.models import ApiKeyRecord
from voicerag.infra.database import create_job, get_job

router = APIRouter(prefix="/v1/ingestions")


@router.post("", status_code=202)
def queue_ingestion(
    request: Request,
    body: CreateIngestionRequest | None = None,
    key: ApiKeyRecord = Depends(require_tenant),
) -> IngestionAcceptedResponse:
    max_pages = body.max_pages if body else None
    limit = load_ingestion_config().max_pages_per_seed
    if max_pages and max_pages > limit:
        raise ApiError(422, "invalid_request", f"max_pages cannot exceed {limit}.")
    job = create_job(request.app.state.services.engine, key.tenant_id, max_pages)
    return IngestionAcceptedResponse(id=job.id, status=job.status)


@router.get("/{job_id}")
def read_ingestion(
    job_id: str, request: Request, key: ApiKeyRecord = Depends(require_tenant)
) -> IngestionJobRecord:
    job = get_job(request.app.state.services.engine, key.tenant_id, job_id)
    if job is None:
        raise ApiError(404, "job_not_found", "No job has that id.")
    return job
