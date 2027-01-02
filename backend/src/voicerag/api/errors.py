"""One error shape for every route: {"error": {"code", "message"}}."""
from __future__ import annotations

import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

from voicerag.api.schemas import ErrorBody, ErrorResponse
from voicerag.core.errors import (
    AccountExistsError,
    ActiveJobError,
    ConfigError,
    SourceLimitError,
    TenantExistsError,
    UnsafeUrlError,
)

logger = logging.getLogger(__name__)

_HTTP_CODES = {400: "bad_request", 404: "not_found", 405: "method_not_allowed"}


class ApiError(Exception):
    """A client-facing failure with a stable code."""

    def __init__(self, status: int, code: str, message: str, headers: dict[str, str] | None = None):
        super().__init__(message)
        self.status, self.code, self.message, self.headers = status, code, message, headers


def error_response(
    status: int, code: str, message: str, headers: dict[str, str] | None = None
) -> JSONResponse:
    body = ErrorResponse(error=ErrorBody(code=code, message=message))
    return JSONResponse(body.model_dump(), status_code=status, headers=headers)


def install_error_handlers(app: FastAPI) -> None:
    """Map library and framework errors onto the shared shape."""

    async def api_error(_: Request, error: ApiError):
        return error_response(error.status, error.code, error.message, error.headers)

    async def invalid_request(_: Request, error: RequestValidationError):
        # Name the field and the problem. Do not echo what the caller sent.
        problems = "; ".join(
            f"{'.'.join(str(part) for part in item['loc'][1:]) or 'body'}: {item['msg']}"
            for item in error.errors()
        )
        return error_response(422, "invalid_request", problems)

    async def http_error(_: Request, error: HTTPException):
        code = _HTTP_CODES.get(error.status_code, "request_failed")
        return error_response(error.status_code, code, str(error.detail))

    async def tenant_exists(_: Request, __: TenantExistsError):
        return error_response(409, "tenant_exists", "That tenant already exists.")

    async def job_active(_: Request, __: ActiveJobError):
        return error_response(409, "job_active", "A job is already queued or running.")

    async def unsafe_url(_: Request, __: UnsafeUrlError):
        return error_response(422, "unsafe_url", "A URL is blocked as unsafe.")

    async def account_exists(_: Request, __: AccountExistsError):
        return error_response(409, "email_taken", "That email already has an account. Sign in instead.")

    async def source_limit(_: Request, error: SourceLimitError):
        return error_response(422, "source_limit", f"{error}.")

    async def not_configured(_: Request, error: ConfigError):
        logger.error("Configuration error: %s", error)
        return error_response(503, "not_configured", "The server is not configured for this request.")

    async def internal_error(_: Request, __: Exception):
        return error_response(500, "internal_error", "Something went wrong.")

    for kind, handler in (
        (ApiError, api_error),
        (RequestValidationError, invalid_request),
        (HTTPException, http_error),
        (TenantExistsError, tenant_exists),
        (ActiveJobError, job_active),
        (UnsafeUrlError, unsafe_url),
        (AccountExistsError, account_exists),
        (SourceLimitError, source_limit),
        (ConfigError, not_configured),
        (Exception, internal_error),
    ):
        app.add_exception_handler(kind, handler)
