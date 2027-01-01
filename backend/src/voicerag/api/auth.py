"""Bearer keys pick the tenant. The admin key only creates tenants."""
from __future__ import annotations

import secrets
from collections import deque
from threading import Lock
from time import monotonic

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from voicerag.api.errors import ApiError
from voicerag.core.config import tenant_path
from voicerag.core.models import ApiKeyRecord
from voicerag.infra.database import verify_api_key

_bearer = HTTPBearer(auto_error=False)


def _unauthorized() -> ApiError:
    return ApiError(401, "unauthorized", "A valid API key is required.", {"WWW-Authenticate": "Bearer"})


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


def require_tenant(
    request: Request, credentials: HTTPAuthorizationCredentials | None = Depends(_bearer)
) -> ApiKeyRecord:
    """Return the caller's key record. Its tenant_id is the only tenant a route may use."""
    services = request.app.state.services
    record = verify_api_key(services.engine, credentials.credentials) if credentials else None
    # A key stops working when its tenant file is gone.
    if record is None or not tenant_path(record.tenant_id).exists():
        raise _unauthorized()
    services.limiter.check(record.id)
    return record


def require_admin(
    request: Request, credentials: HTTPAuthorizationCredentials | None = Depends(_bearer)
) -> None:
    """Allow only ADMIN_API_KEY. Tenant creation is off when it is unset."""
    services = request.app.state.services
    expected = services.admin_key.encode()
    if not expected or not credentials or not secrets.compare_digest(credentials.credentials.encode(), expected):
        raise _unauthorized()
    services.limiter.check("admin")
