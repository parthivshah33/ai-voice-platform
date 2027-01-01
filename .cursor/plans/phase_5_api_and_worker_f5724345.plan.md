---
name: Phase 5 API and Worker
overview: Add a FastAPI server, a two-table SQLite database (API keys and ingestion jobs), and a worker that runs ingestion jobs. Tenant settings stay in YAML. Every Phase 5 data model is a Pydantic v2 BaseModel, and every CLI keeps working without the API.
todos:
  - id: docs-design
    content: Write docs/db-design.md and ADR 0025, update the development plan, DECISIONS.md and AGENTS.md, and add database follow-ups to TODO_LATER.md
    status: completed
  - id: tenant-yaml-purge
    content: Add safe tenant YAML create and add-source functions that validate through Pydantic, and limit --purge to the selected tenant's points
    status: completed
  - id: database-keys
    content: Add infra/database.py with api_keys and ingestion_jobs returning Pydantic records, the keys CLI, the api extra and ADMIN_API_KEY
    status: completed
  - id: worker
    content: Add the single-process worker that claims jobs and calls crawl_and_ingest with per-job output folders
    status: completed
  - id: api-chat
    content: Add the FastAPI app, Pydantic request and response models, auth, error format, rate limit, tenant, source, ingestion and health routes, and streamed chat
    status: completed
  - id: voice-offer
    content: Add POST and PATCH /v1/voice/offer with Pydantic offer models, run_call, tenant ownership checks and a call limit
    status: completed
  - id: verify
    content: Run the unit and integration tests, then the live check with a new small test tenant, confirming Zerodha data is unchanged
    status: completed
  - id: walkthrough
    content: Write docs/phase-5.md, update README.md, report results and stop before Phase 6
    status: completed
isProject: false
---

# Phase 5: API, jobs database and worker

## Scope

Approving this plan also approves the database design below, so the "design first, then wait" step in the development plan is covered. The design still gets written to `docs/db-design.md` first.

Your decisions:

- **Tenant settings stay in YAML.** The API writes `backend/config/tenants/<id>.yaml`. SQLite holds only keys and jobs.
- **No `conversations` table.** It moves to `TODO_LATER.md`. Agno does not save history today: `CallHistory` is in memory, blocks Agno's automatic writes and is cleared on disconnect. Chat over the API works the same way, so an API restart forgets open chats.

Not in this phase: dashboard, widget changes, open Phase 4 checks, formal evals, deployment.

**Pydantic v2 only.** Every Phase 5 data model is a `pydantic.BaseModel`. Do not add `@dataclass`, `dataclasses`, `NamedTuple`, or `TypedDict` for records. YAML loaders, API input and output, database records, job summaries, chat events, and voice offer bodies all use `BaseModel`. SQLAlchemy mapped classes stay persistence-only and convert to Pydantic before leaving `infra/database.py`. Pipecat's own dataclasses (`SmallWebRTCRequest`, `IceCandidate`, `SmallWebRTCPatchRequest`) stay inside the library. The API parses those bodies with Pydantic first, then copies fields into the Pipecat objects at the call site.

```mermaid
flowchart LR
  client[API client] -->|"Bearer key"| api[FastAPI]
  api --> yaml[Tenant YAML]
  api --> db["SQLite: api_keys, ingestion_jobs"]
  api --> conv[Conversation and run_call]
  worker[Worker] -->|claims job| db
  worker --> ingest[crawl_and_ingest]
  cli[Existing CLIs] --> ingest
  cli --> conv
  ingest --> qdrant[Qdrant]
  conv --> qdrant
```

## Database

SQLite at `data/app.db` (already gitignored), using synchronous SQLAlchemy 2, WAL mode and a busy timeout. Tables come from `create_all`. Alembic waits until the schema first changes.

| Table            | Columns                                                                                                                                                                |
| ---------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `api_keys`       | `id`, `tenant_id`, `key_hash` (SHA-256, unique), `prefix`, `created_at`, `revoked_at`                                                                                  |
| `ingestion_jobs` | `id`, `tenant_id`, `status` (`queued`, `running`, `succeeded`, `failed`), `max_pages`, `pages`, `chunks`, `points`, `error`, `created_at`, `started_at`, `finished_at` |

A partial unique index allows one queued or running job per tenant.

Database functions return Pydantic records, not ORM rows or dicts:

- `ApiKeyRecord`: `id`, `tenant_id`, `prefix`, `created_at`, `revoked_at`. The raw key is never stored and never returned after creation.
- `CreatedApiKey`: the same fields plus the one-time plaintext `key`.
- `IngestionJobRecord`: `id`, `tenant_id`, `status`, `max_pages`, `pages`, `chunks`, `points`, `error`, `created_at`, `started_at`, `finished_at`.

## Data models

Add these `BaseModel` types. Request models use `model_config = ConfigDict(extra="forbid")`. Frozen models match the existing config loaders.

| Model                                                    | Role                                                                                                                 |
| -------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------- |
| `ApiConfig`                                              | Bind host, port, request limit, chat idle timeout, max conversations, max voice calls                                |
| `WorkerConfig`                                           | Poll interval                                                                                                        |
| `CreateTenantRequest` / `TenantCreatedResponse`          | Admin tenant create                                                                                                  |
| `AddSourceRequest` / `SourceResponse`                    | Add a seed URL                                                                                                       |
| `CreateIngestionRequest` / `IngestionAcceptedResponse`   | Queue a job                                                                                                          |
| `ChatRequest`                                            | `message` and optional `conversation_id`                                                                             |
| `ChatStatusEvent` / `ChatAnswerEvent` / `ChatErrorEvent` | Server-sent event payloads                                                                                           |
| `VoiceOfferRequest` / `VoiceOfferResponse`               | SDP offer and answer. Fields match Pipecat's offer body, including optional `pc_id`, `restart_pc` and `request_data` |
| `IceCandidateModel` / `VoicePatchRequest`                | ICE candidate patches                                                                                                |
| `HealthResponse`                                         | Database and Qdrant status                                                                                           |
| `ErrorBody` / `ErrorResponse`                            | One error shape: `{"error": {"code", "message"}}`                                                                    |

Reuse the existing `TenantConfig`, `Turn`, and `Record` models. New tenant YAML writes validate through `TenantConfig` before the file is replaced.

## Endpoints

| Endpoint                           | Auth            | Behaviour                                                                |
| ---------------------------------- | --------------- | ------------------------------------------------------------------------ |
| `POST /v1/tenants`                 | `ADMIN_API_KEY` | Create the YAML and return the tenant key once. 409 if the tenant exists |
| `POST /v1/sources`                 | tenant key      | Add a safe seed URL and its host to the tenant YAML                      |
| `POST /v1/ingestions`              | tenant key      | Queue a job with optional `max_pages`, return 202. 409 if one is active  |
| `GET /v1/ingestions/{id}`          | tenant key      | Job status. 404 for another tenant's job                                 |
| `POST /v1/chat`                    | tenant key      | Server-sent events, with optional `conversation_id` for follow-ups       |
| `POST` and `PATCH /v1/voice/offer` | tenant key      | WebRTC offer and ICE candidates                                          |
| `GET /v1/health`                   | none            | Database and Qdrant status                                               |

Rules for every route:

- The tenant comes only from the API key. Request schemas forbid extra fields, so a `tenant_id` in the body is rejected.
- Errors use one shape: `{"error": {"code", "message"}}`, produced from `ErrorResponse`.
- Each key has an in-memory request limit.
- FastAPI routes take and return Pydantic models. Do not accept or return untyped dicts.

## Implementation steps

### 1. Documents first

- Write `docs/db-design.md` with the tables, Pydantic records, endpoints and what stays in YAML and Qdrant.
- Add ADR 0025: SQLite for keys and jobs, YAML for tenants. Index it in `docs/adr/README.md` and `DECISIONS.md`, and close A12.
- Update Phase 5 in the development plan and the current phase in `AGENTS.md`. Note that the Phase 4 checks are deferred, not finished.
- Add a "Database follow-ups" section to `TODO_LATER.md`:
  - conversations table, or a persistent Agno database, with consent and retention rules
  - tenants and sources tables to replace YAML writes
  - Alembic and Postgres
  - multiple workers, job retries and cancellation
  - tenant deletion and browser-safe widget keys

### 2. Tenant writes and safe purge

- In `core/config.py`, add `create_tenant_config()` and `add_tenant_source()`. Accept `CreateTenantRequest` or `AddSourceRequest`, validate through `TenantConfig`, write to a temporary file, then use `os.replace` under a lock.
- Add `ApiConfig` and `WorkerConfig` loaders that follow the existing `_load_component()` pattern.
- Accept only lowercase slug tenant ids and reject Windows reserved names such as `con`.
- Derive `allow_hosts` from the site and source URLs. Check URLs with the existing `is_safe_url`.
- **Fix `--purge`.** It currently drops the whole shared Qdrant collection, so purging one tenant would erase every other tenant. Make the CLI and `scripts/purge_ingestion_data.py` delete only the selected tenant's points.

Adding a source rewrites that YAML file, so hand-written comments in it are lost.

### 3. Database and keys

- Add `infra/database.py` with the two tables and small functions to create, verify and revoke keys, and to create, claim and finish jobs. Map each row to `ApiKeyRecord`, `CreatedApiKey` or `IngestionJobRecord` before returning it.
- Do not use SQLAlchemy `MappedAsDataclass` or any dataclass mapping.
- Add `python -m voicerag.api.keys create|revoke` so the existing `zerodha` tenant can get a key.
- Add an `api` extra to `backend/pyproject.toml` with pinned FastAPI, Uvicorn and SQLAlchemy. Match the installed FastAPI 0.170.8 and Uvicorn 0.58.0, then update the lockfile.
- Add `ADMIN_API_KEY` to `.env.example`.

### 4. Worker

- Add `python -m voicerag.worker`, with its poll interval in `backend/config/worker.yaml`, loaded as `WorkerConfig`.
- Claim the oldest job atomically and call the existing `crawl_and_ingest()`.
- Write artifacts to `data/<tenant>/jobs/<job_id>/`. This protects `data/zerodha/crawled_pages.jsonl`, which the golden evals depend on.
- On startup, mark leftover `running` jobs as failed. This phase supports one worker process.
- Store a short safe error in the job and keep full details in the worker log.

### 5. API and chat

- Add `api/main.py`, `auth.py`, `schemas.py` and `routes/`. Put every request, response and event model in `schemas.py` as Pydantic v2 `BaseModel` types. Run with `python -m voicerag.api`, bound to `127.0.0.1:8000`. Put limits in `backend/config/api.yaml`, loaded as `ApiConfig`.
- At startup, create the Qdrant collection only if it is missing, then open `local_search()` once. Extract a small helper from `local_session()` so each tenant's `RagSession` shares that client and embedder.
- Keep live `Conversation` objects in memory, keyed by tenant and conversation id, with an idle timeout and a maximum count. Return 409 if a conversation is already answering.
- Call `respond()`, send the reply, then call `mark_delivered()`. Replies are checked in full before sending, so the stream carries a status event and then the complete answer, not individual tokens.

### 6. Voice

- Parse offer and ICE bodies as `VoiceOfferRequest` and `VoicePatchRequest`. Convert those models into Pipecat's dataclasses only at the handler call. Return `VoiceOfferResponse`.
- Use Pipecat's `SmallWebRTCRequestHandler` with the existing `run_call()`. Start each call as a tracked background task so the SDP answer returns immediately.
- Record which tenant owns each `pc_id`, and check it on renegotiation and ICE requests.
- Default to one active call, because Phase 4 concurrency is untested. Make the limit configurable.
- Leave the widget and `python -m voicerag.voice` unchanged. A browser must not hold a tenant key, so Phase 6 will proxy signalling through Next.js.

### 7. Walkthrough

Write `docs/phase-5.md` with run commands, sample requests and the path of a request through the code. Update `README.md`, then stop before Phase 6.

## Verification

Automated tests use temporary config folders, a temporary SQLite file, in-memory Qdrant and fake models:

- Tenant A cannot read tenant B's job, chat, voice connection or passages.
- Missing, wrong and revoked keys return 401. A tenant key cannot create tenants.
- Duplicate tenants, unsafe URLs, a second active job and rate limits return the right errors.
- A job moves from queued to succeeded, and a failing job records a safe error.
- Purging one tenant leaves the other tenant's points in place.
- An interrupted chat reply is not added to history.
- New Phase 5 modules contain no `@dataclass` or `dataclasses` import. Request models reject unknown fields. Database helpers return Pydantic records.

Run:

```powershell
python -m unittest discover -s backend/tests -t backend
python -m unittest discover -s evals/tests -t .
```

Live check, using a **new small test tenant**:

1. Create the tenant, add a source, and run a job with `max_pages` of 5.
2. Ask one chat question and one follow-up. This makes a few paid OpenAI calls.
3. Stop the API and run the ingestion CLI for the same tenant.
4. Confirm Zerodha's point count and crawl file hash have not changed.

Do not run a job for `zerodha`. Each ingest replaces that tenant's vectors, so a 5-page job would remove most of its content.

## Done when

- The isolation tests pass.
- One job runs end to end through the API and worker.
- The ingestion CLI works with the API stopped.
- The voice offer route returns a valid SDP answer in a test. A spoken call through this route is checked in Phase 6, when a browser client can use it.
