"""Build the FastAPI app. Shared resources open once per process."""
from __future__ import annotations

import os
from contextlib import asynccontextmanager, contextmanager

from fastapi import FastAPI

from voicerag.agent.conversation import Conversation
from voicerag.api.auth import RateLimiter
from voicerag.api.chat import ChatStore
from voicerag.api.errors import install_error_handlers
from voicerag.api.routes import accounts, chat, health, ingestions, tenants, voice, widget
from voicerag.api.voice import VoiceCalls
from voicerag.core.config import (
    ApiConfig,
    IceServerConfig,
    load_api_config,
    load_environment,
    load_ice_servers,
    load_tenant_config,
)
from voicerag.infra.database import open_database
from voicerag.infra.local_search import ensure_search_collection, local_search
from voicerag.rag.pipeline import RagSession, bound_session


@contextmanager
def _open_search():
    ensure_search_collection()
    with local_search() as resources:
        yield resources


class Services:
    """State shared by requests in this process."""

    def __init__(
        self,
        config: ApiConfig,
        admin_key: str,
        open_conversation,
        run_call,
        speech_key,
        signup_code: str,
        ice_servers: list[IceServerConfig],
    ):
        self.config = config
        self.admin_key = admin_key
        self.signup_code = signup_code
        self.ice_servers = ice_servers
        self.engine = self.client = self.embedder = None
        self.limiter = RateLimiter(config.requests_per_minute)
        self.auth_limiter = RateLimiter(config.auth_attempts_per_minute)
        self.chats = ChatStore(config, lambda tenant_id: open_conversation(self.session(tenant_id)))
        self.calls = VoiceCalls(
            config,
            self.session,
            run_call=run_call,
            speech_key=speech_key,
            ice_servers=ice_servers,
        )

    def session(self, tenant_id: str) -> RagSession:
        """Read the tenant fresh, so source and policy edits reach new conversations."""
        return bound_session(load_tenant_config(tenant_id), self.client, self.embedder)


def create_app(
    *,
    config: ApiConfig | None = None,
    database=None,
    admin_key: str | None = None,
    search_resources=_open_search,
    open_conversation=Conversation,
    run_call=None,
    speech_key: str | None = None,
    signup_code: str | None = None,
    ice_servers: list[IceServerConfig] | None = None,
) -> FastAPI:
    """Create the app. The keyword arguments let tests supply temporary and fake parts."""
    load_environment()
    services = Services(
        config or load_api_config(),
        os.getenv("ADMIN_API_KEY", "").strip() if admin_key is None else admin_key,
        open_conversation,
        run_call,
        speech_key,
        os.getenv("SIGNUP_CODE", "").strip() if signup_code is None else signup_code,
        load_ice_servers() if ice_servers is None else ice_servers,
    )

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        services.engine = database or open_database()
        try:
            with search_resources() as (client, embedder):
                services.client, services.embedder = client, embedder
                try:
                    yield
                finally:
                    await services.calls.close()
                    await services.chats.close()
        finally:
            if database is None:
                services.engine.dispose()

    app = FastAPI(title="voicerag", version="1", lifespan=lifespan)
    app.state.services = services
    install_error_handlers(app)
    for module in (accounts, tenants, ingestions, chat, voice, widget, health):
        app.include_router(module.router)
    return app
