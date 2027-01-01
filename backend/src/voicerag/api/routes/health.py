"""Unauthenticated database and Qdrant status."""
from __future__ import annotations

from fastapi import APIRouter, Request, Response

from voicerag.api.schemas import HealthResponse
from voicerag.infra.database import ping

router = APIRouter(prefix="/v1")


@router.get("/health")
def health(request: Request, response: Response) -> HealthResponse:
    services = request.app.state.services
    database = ping(services.engine)
    try:
        services.client.get_collections()
        qdrant = True
    except Exception:
        qdrant = False
    if not (database and qdrant):
        response.status_code = 503
    return HealthResponse(status="ok" if database and qdrant else "degraded", database=database, qdrant=qdrant)
