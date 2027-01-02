"""A test app with two tenants, a temporary database, in-memory Qdrant and a fake model."""
import tempfile
from contextlib import contextmanager
from pathlib import Path

import numpy as np
from fastapi.testclient import TestClient
from qdrant_client import QdrantClient

from tests.phase5_support import use_temp_config
from voicerag.agent.conversation import Conversation
from voicerag.api.main import create_app
from voicerag.core.config import ApiConfig, create_tenant_config
from voicerag.core.models import CreateTenantRequest
from voicerag.infra import database as db
from voicerag.infra.vector_store import replace_tenant_chunks

ADMIN = "admin-test-key"
COLLECTION = "chunks__api_test"


class Embedder:
    collection_name = COLLECTION

    def embed_query(self, _text):
        return np.asarray([1, 0, 0, 0], dtype="float32")


class FakeRuntime:
    """Stands in for the Agno agent: the reply is whatever this tenant's search returns."""

    def __init__(self, rag):
        self.rag = rag
        self.history: list[str] = []
        self.gate = None
        self.closed = False
        self.runs = 0

    async def run(self, turn):
        self.runs += 1
        if self.gate is not None:
            await self.gate.wait()
        turn.result = await self.rag.search(turn.question)
        passages = " ".join(hit.chunk.text for hit in turn.result.chunks)
        return f"{passages} Earlier replies: {len(self.history)}."

    def settle(self, turn, *, delivered):
        if delivered:
            self.history.append(turn.reply)

    async def cancel(self, _turn_id):
        pass

    def close(self):
        self.closed = True


def _chunk(tenant: str) -> dict:
    return {
        "tenant_id": tenant,
        "chunk_id": f"{tenant}-1",
        "source_type": "website",
        "url": f"https://{tenant}.example/",
        "title": tenant,
        "headings": {},
        "context": tenant,
        "text": f"Only {tenant} knows this.",
        "tokens": 5,
        "chunk_index": 0,
    }


def auth(key: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {key}"}


class ApiFixture:
    """Call `setup(case)` from setUp. Gives `client`, `keys` and `runtimes`."""

    def __init__(
        self, case, *, run_call=None, speech_key="test-speech-key", signup_code="", ice_servers=None, **limits
    ):
        self.config_dir = use_temp_config(case)
        temp = tempfile.TemporaryDirectory()
        case.addCleanup(temp.cleanup)
        self.engine = db.open_database(Path(temp.name) / "app.db")
        case.addCleanup(self.engine.dispose)
        self.qdrant = QdrantClient(":memory:")
        case.addCleanup(self.qdrant.close)
        self.keys = {}
        self.runtimes: list[FakeRuntime] = []
        for tenant in ("alpha", "beta"):
            create_tenant_config(
                CreateTenantRequest(
                    tenant_id=tenant,
                    display_name=tenant.title(),
                    site_url=f"https://{tenant}.example/",
                    policy_lines=["Stay on topic."],
                )
            )
            replace_tenant_chunks(
                self.qdrant, COLLECTION, tenant, [_chunk(tenant)], np.asarray([[1, 0, 0, 0]], dtype="float32")
            )
            self.keys[tenant] = db.create_api_key(self.engine, tenant).key

        @contextmanager
        def search():
            yield self.qdrant, Embedder()

        def open_conversation(rag):
            self.runtimes.append(FakeRuntime(rag))
            return Conversation(rag, runtime=self.runtimes[-1])

        settings = {
            "host": "127.0.0.1",
            "port": 8000,
            "requests_per_minute": 100,
            "conversation_idle_seconds": 900,
            "max_conversations": 10,
            "max_voice_calls": 1,
            "voice_connect_seconds": 20,
            "voice_silence_seconds": 10,
            "voice_busy_wait_seconds": 0.05,
            "max_sources": 3,
            "session_days": 7,
            "default_policy_lines": ["Say you do not know."],
            "auth_attempts_per_minute": 100,
        }
        self.app = create_app(
            config=ApiConfig(**{**settings, **limits}),
            database=self.engine,
            admin_key=ADMIN,
            search_resources=search,
            open_conversation=open_conversation,
            run_call=run_call,
            speech_key=speech_key,
            signup_code=signup_code,
            ice_servers=ice_servers or [],
        )
        self.client = TestClient(self.app)
        self.client.__enter__()
        case.addCleanup(self.client.__exit__, None, None, None)
