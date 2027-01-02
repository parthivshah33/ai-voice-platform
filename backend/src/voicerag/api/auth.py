"""Bearer tokens pick the tenant: an API key or a login session. The admin key only creates tenants."""
from __future__ import annotations

import secrets
from collections import deque
from threading import Lock
from time import monotonic

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from voicerag.api.errors import ApiError
from voicerag.api.schemas import Caller
from voicerag.core.config import tenant_path
from voicerag.core.models import UserRecord
from voicerag.infra.database import SESSION_PREFIX, verify_api_key, verify_session

_bearer = HTTPBearer(auto_error=False)
_LOOPBACK = {"127.0.0.1", "::1"}


def _unauthorized() -> ApiError:
    return ApiError(401, "unauthorized", "A valid API key or session is required.", {"WWW-Authenticate": "Bearer"})


class RateLimiter:
    """Sliding one-minute window per key, held in memory."""

    def __init__(self, per_minute: int, clock=monotonic):
        self.per_minute = per_minute
        self.clock = clock
        self.calls: dict[str, deque[float]] = {}
        self.lock = Lock()

    def check(self, key: str) -> None:
        with self.lock:
            now = self.clock()
            calls = self.calls.setdefault(key, deque())
            while calls and calls[0] <= now - 60:
                calls.popleft()
            if len(calls) >= self.per_minute:
                wait = max(1, int(60 - (now - calls[0])))
                raise ApiError(429, "rate_limited", "Too many requests.", {"Retry-After": str(wait)})
            calls.append(now)


def client_ip(request: Request) -> str:
    """The visitor's address. A forwarded one is trusted only from a server on this machine."""
    peer = request.client.host if request.client else ""
    forwarded = request.headers.get("x-client-ip", "").strip()
    if forwarded and peer in _LOOPBACK:
        return forwarded[:64]
    return peer or "unknown"


def require_tenant(
    request: Request, credentials: HTTPAuthorizationCredentials | None = Depends(_bearer)
) -> Caller:
    """Return the caller. Its tenant_id is the only tenant a route may use."""
    services = request.app.state.services
    token = credentials.credentials if credentials else ""
    record = None
    if token.startswith(SESSION_PREFIX):
        record = verify_session(services.engine, token)
    elif token:
        record = verify_api_key(services.engine, token)
    # A key or session stops working when its tenant file is gone.
    if record is None or not tenant_path(record.tenant_id).exists():
        raise _unauthorized()
    services.limiter.check(record.id)
    return Caller(id=record.id, tenant_id=record.tenant_id)


def require_user(
    request: Request, credentials: HTTPAuthorizationCredentials | None = Depends(_bearer)
) -> UserRecord:
    """Return the logged-in business. API keys do not count."""
    services = request.app.state.services
    user = verify_session(services.engine, credentials.credentials) if credentials else None
    if user is None or not tenant_path(user.tenant_id).exists():
        raise _unauthorized()
    services.limiter.check(user.id)
    return user


def bearer_token(credentials: HTTPAuthorizationCredentials | None = Depends(_bearer)) -> str:
    """Return the raw token, for ending a session."""
    if credentials is None:
        raise _unauthorized()
    return credentials.credentials


def require_admin(
    request: Request, credentials: HTTPAuthorizationCredentials | None = Depends(_bearer)
) -> None:
    """Allow only ADMIN_API_KEY. Tenant creation is off when it is unset."""
    services = request.app.state.services
    expected = services.admin_key.encode()
    if not expected or not credentials or not secrets.compare_digest(credentials.credentials.encode(), expected):
        raise _unauthorized()
    services.limiter.check("admin")
