"""Request, response and event bodies. The tenant never comes from a request body."""
from __future__ import annotations

from typing import Literal

from pydantic import AliasChoices, BaseModel, ConfigDict, Field, JsonValue, field_validator

from voicerag.core.config import IceServerConfig
from voicerag.core.models import (
    AddSourceRequest,
    CreateTenantRequest,
    Email,
    IngestionJobRecord,
    JobStatus,
    Password,
    TypedUrl,
    UtcDatetime,
)

__all__ = [
    "AddSourceRequest",
    "AuthOptionsResponse",
    "Caller",
    "ChatAnswerEvent",
    "ChatErrorEvent",
    "ChatRequest",
    "ChatStatusEvent",
    "CreateIngestionRequest",
    "CreateTenantRequest",
    "ErrorBody",
    "ErrorResponse",
    "HealthResponse",
    "IceCandidateModel",
    "IngestionAcceptedResponse",
    "IngestionJobRecord",
    "LoginRequest",
    "MeResponse",
    "ReplaceSourcesRequest",
    "SessionResponse",
    "SignupRequest",
    "SourceResponse",
    "TenantCreatedResponse",
    "VoiceOfferRequest",
    "VoiceOfferResponse",
    "VoicePatchRequest",
    "VoicePatchResponse",
    "WidgetResponse",
]


class _Request(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


class _Response(BaseModel):
    model_config = ConfigDict(frozen=True)


class ErrorBody(_Response):
    code: str
    message: str


class ErrorResponse(_Response):
    error: ErrorBody


class Caller(_Response):
    """Who sent a request: an API key or a logged-in user."""

    id: str
    tenant_id: str


class SignupRequest(_Request):
    company_name: str = Field(min_length=1, max_length=200)
    website_url: TypedUrl
    email: Email
    password: Password
    access_code: str | None = Field(default=None, max_length=200)

    @field_validator("company_name")
    @classmethod
    def _not_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Enter your company name")
        return value.strip()


class LoginRequest(_Request):
    email: str = Field(min_length=1, max_length=254)
    password: str = Field(min_length=1, max_length=200)


class SessionResponse(_Response):
    token: str
    expires_at: UtcDatetime
    tenant_id: str


class AuthOptionsResponse(_Response):
    access_code_required: bool


class MeResponse(_Response):
    tenant_id: str
    company_name: str
    email: str
    site_url: str
    seed_urls: list[str]
    max_sources: int
    latest_job: IngestionJobRecord | None
    # True once the agent has indexed text to answer from.
    has_content: bool


class ReplaceSourcesRequest(_Request):
    urls: list[TypedUrl] = Field(min_length=1, max_length=20)


class WidgetResponse(_Response):
    tenant_id: str
    display_name: str
    site_url: str
    ice_servers: list[IceServerConfig]


class TenantCreatedResponse(_Response):
    tenant_id: str
    key_id: str
    api_key: str


class SourceResponse(_Response):
    tenant_id: str
    seed_urls: list[str]
    allow_hosts: list[str]


class CreateIngestionRequest(_Request):
    max_pages: int | None = Field(default=None, ge=1)


class IngestionAcceptedResponse(_Response):
    id: str
    status: JobStatus


class ChatRequest(_Request):
    message: str = Field(min_length=1, max_length=4000)
    conversation_id: str | None = Field(default=None, max_length=64)


class ChatStatusEvent(_Response):
    conversation_id: str
    status: Literal["working"] = "working"


class ChatAnswerEvent(_Response):
    conversation_id: str
    turn_id: str
    reply: str
    outcome: str


class ChatErrorEvent(_Response):
    conversation_id: str
    code: str
    message: str


class HealthResponse(_Response):
    status: Literal["ok", "degraded"]
    database: bool
    qdrant: bool


class VoiceOfferRequest(_Request):
    sdp: str = Field(min_length=1)
    type: Literal["offer"]
    pc_id: str | None = None
    restart_pc: bool | None = None
    # Accepted because browser clients send it. The server ignores it.
    request_data: JsonValue = Field(default=None, validation_alias=AliasChoices("request_data", "requestData"))

    @field_validator("sdp")
    @classmethod
    def _offers_audio(cls, sdp: str) -> str:
        # aiortc answers arbitrary text with an empty session, which would hold a call line.
        if not sdp.startswith("v=0") or "\nm=audio " not in sdp:
            raise ValueError("sdp must be a session description that offers audio")
        return sdp


class VoiceOfferResponse(_Response):
    sdp: str
    type: str
    pc_id: str


class IceCandidateModel(_Request):
    candidate: str
    sdp_mid: str
    sdp_mline_index: int


class VoicePatchRequest(_Request):
    pc_id: str
    candidates: list[IceCandidateModel] = Field(max_length=50)


class VoicePatchResponse(_Response):
    status: Literal["success"] = "success"
