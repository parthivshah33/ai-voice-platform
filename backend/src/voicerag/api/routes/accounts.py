"""Business signup, login, logout and the dashboard summary."""
from __future__ import annotations

import logging
import re
import secrets
import unicodedata

from fastapi import APIRouter, Depends, Request, Response

from voicerag.api.auth import bearer_token, client_ip, require_user
from voicerag.api.errors import ApiError
from voicerag.api.schemas import AuthOptionsResponse, LoginRequest, MeResponse, SessionResponse, SignupRequest
from voicerag.core.config import create_tenant_config, delete_tenant_config, load_tenant_config
from voicerag.core.errors import TenantExistsError
from voicerag.core.models import WINDOWS_RESERVED_NAMES, CreateTenantRequest, UserRecord
from voicerag.core.passwords import hash_password, verify_password
from voicerag.infra import database as db
from voicerag.infra.vector_store import tenant_count

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/v1")

# Checked when an email is unknown, so both failures take the same time.
_NO_SUCH_USER = hash_password(secrets.token_urlsafe(16))


def _slug(name: str) -> str:
    ascii_name = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", ascii_name.lower()).strip("-")[:48].strip("-") or "company"


def _points(services, tenant_id: str) -> int:
    try:
        return tenant_count(services.client, services.embedder.collection_name, tenant_id)
    except Exception as error:
        logger.warning("Vector store unavailable: %s", type(error).__name__)
        raise ApiError(503, "search_unavailable", "The search index is not reachable.") from error


def _create_tenant(services, body: SignupRequest):
    """Write a tenant file under an id that no stored data already uses."""
    base = _slug(body.company_name)
    candidates = [base] if base not in WINDOWS_RESERVED_NAMES else []
    candidates += [f"{base}-{secrets.token_hex(2)}" for _ in range(5)]
    for tenant_id in candidates:
        # Leftover keys or vectors under a removed tenant must never pass to a new business.
        if db.tenant_id_in_use(services.engine, tenant_id) or _points(services, tenant_id):
            continue
        try:
            return create_tenant_config(
                CreateTenantRequest(
                    tenant_id=tenant_id,
                    display_name=body.company_name,
                    site_url=body.website_url,
                    policy_lines=services.config.default_policy_lines,
                )
            )
        except TenantExistsError:
            continue
    raise ApiError(409, "tenant_exists", "That company name is taken. Try a slightly different one.")


def _new_session(services, user: UserRecord) -> SessionResponse:
    session = db.create_session(services.engine, user.id, services.config.session_days)
    return SessionResponse(token=session.token, expires_at=session.expires_at, tenant_id=user.tenant_id)


@router.get("/auth/options")
def auth_options(request: Request) -> AuthOptionsResponse:
    return AuthOptionsResponse(access_code_required=bool(request.app.state.services.signup_code))


@router.post("/auth/signup", status_code=201)
def signup(body: SignupRequest, request: Request) -> SessionResponse:
    services = request.app.state.services
    services.auth_limiter.check(client_ip(request))
    if services.signup_code and not secrets.compare_digest(
        (body.access_code or "").encode(), services.signup_code.encode()
    ):
        raise ApiError(403, "access_code_invalid", "The access code is not correct.")
    if db.find_login(services.engine, body.email):
        raise ApiError(409, "email_taken", "That email already has an account. Sign in instead.")
    tenant = _create_tenant(services, body)
    try:
        user = db.create_user(services.engine, tenant.tenant_id, body.email, hash_password(body.password))
    except Exception:
        delete_tenant_config(tenant.tenant_id)
        raise
    return _new_session(services, user)


@router.post("/auth/login")
def login(body: LoginRequest, request: Request) -> SessionResponse:
    services = request.app.state.services
    services.auth_limiter.check(client_ip(request))
    found = db.find_login(services.engine, body.email)
    matches = verify_password(body.password, found[1] if found else _NO_SUCH_USER)
    if not found or not matches:
        raise ApiError(401, "invalid_login", "The email or password is not correct.")
    return _new_session(services, found[0])


@router.post("/auth/logout", status_code=204)
def logout(request: Request, token: str = Depends(bearer_token)) -> Response:
    db.delete_session(request.app.state.services.engine, token)
    return Response(status_code=204)


@router.get("/me")
def me(request: Request, user: UserRecord = Depends(require_user)) -> MeResponse:
    services = request.app.state.services
    tenant = load_tenant_config(user.tenant_id)
    jobs = db.list_jobs(services.engine, user.tenant_id, limit=1)
    return MeResponse(
        tenant_id=tenant.tenant_id,
        company_name=tenant.display_name,
        email=user.email,
        site_url=tenant.site_url,
        seed_urls=tenant.seed_urls,
        max_sources=services.config.max_sources,
        latest_job=jobs[0] if jobs else None,
        has_content=_points(services, user.tenant_id) > 0,
    )
