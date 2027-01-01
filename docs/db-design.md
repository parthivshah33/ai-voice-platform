# Phase 5 database and API design

Approved with the Phase 5 plan. The decision record is [ADR 0025](adr/0025-sqlite-keys-jobs-yaml-tenants.md).

## Where data lives

| Data | Store |
| --- | --- |
| Tenant settings: name, site, seeds, allowed hosts, policy lines | `backend/config/tenants/<tenant_id>.yaml` |
| API keys (hashed) and ingestion jobs | SQLite, `data/app.db` |
| Chunks and vectors | Qdrant |
| Crawl, chunk and embedding files from API jobs | `data/<tenant_id>/jobs/<job_id>/` |
| Open chats and calls | API process memory only |

There is no `conversations` table. A restart of the API forgets open chats.

## Tables

SQLite uses synchronous SQLAlchemy 2, WAL mode and a busy timeout. `create_all` creates the tables. Alembic waits until the schema first changes.

| Table | Columns |
| --- | --- |
| `api_keys` | `id`, `tenant_id`, `key_hash` (SHA-256, unique), `prefix`, `created_at`, `revoked_at` |
| `ingestion_jobs` | `id`, `tenant_id`, `status`, `max_pages`, `pages`, `chunks`, `points`, `error`, `created_at`, `started_at`, `finished_at` |

`status` is `queued`, `running`, `succeeded` or `failed`. A partial unique index allows one queued or running job per tenant.

A job claim is one `UPDATE ... RETURNING` statement, so a job cannot be claimed twice. Phase 5 supports one worker process. When the worker starts, it marks leftover `running` jobs as failed.

## Records

Every data model is a Pydantic v2 `BaseModel`. SQLAlchemy rows never leave `infra/database.py`.

| Model | Fields |
| --- | --- |
| `ApiKeyRecord` | `id`, `tenant_id`, `prefix`, `created_at`, `revoked_at` |
| `CreatedApiKey` | `ApiKeyRecord` fields plus the plaintext `key`, returned once |
| `IngestionJobRecord` | every `ingestion_jobs` column |

The records, `CreateTenantRequest` and `AddSourceRequest` live in `core/models.py`, because `core` and `infra` cannot import from `api`. The other request, response and event models live in `api/schemas.py`.

## Endpoints

| Endpoint | Auth | Success | Errors |
| --- | --- | --- | --- |
| `POST /v1/tenants` | `ADMIN_API_KEY` | 201 with the tenant key | 409 tenant exists, 422 unsafe URL |
| `POST /v1/sources` | tenant key | 201 with seeds and allowed hosts | 422 unsafe URL |
| `POST /v1/ingestions` | tenant key | 202 with the job id | 409 a job is active |
| `GET /v1/ingestions/{id}` | tenant key | 200 with the job | 404, also for another tenant's job |
| `POST /v1/chat` | tenant key | server-sent events | 404 unknown conversation, 409 still answering, 503 limit reached |
| `POST /v1/voice/offer` | tenant key | 200 with the SDP answer | 404, 422 bad offer, 503 busy or unavailable |
| `PATCH /v1/voice/offer` | tenant key | 200 | 404 for a connection the tenant does not own |
| `GET /v1/health` | none | 200 when both stores answer | 503 when degraded |

Rules:

- The tenant comes only from the API key. Request models reject unknown fields, so a `tenant_id` in a body is a 422. Admin tenant creation is the one request that names a tenant.
- Every error is `{"error": {"code": "...", "message": "..."}}`.
- Each key has an in-memory request limit per minute (429).

Send a key as `Authorization: Bearer <key>`. Keys are random 256-bit values, so a plain SHA-256 hash is enough. A browser must never hold a tenant key.

## Chat events

`POST /v1/chat` takes `message` and an optional `conversation_id`. The stream has a `status` event and then one `answer` or `error` event. Replies are checked in full before sending, so there are no token events. A reply enters history only after it has been sent.
