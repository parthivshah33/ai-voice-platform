# 0025. SQLite for keys and jobs, YAML for tenants

- Status: Accepted
- Date: 2027-01-01
- Plan ref: A12, A9, A14, A18

## Context

Phase 5 adds an API and an ingestion worker. The API needs to know which tenant a caller belongs to, and the worker needs a queue it shares with the API. The CLI, evals and the visitor widget already read tenant settings from YAML. The goal is a working prototype with little new machinery.

## Decision

- SQLite (`data/app.db`) through synchronous SQLAlchemy 2 holds two tables: `api_keys` and `ingestion_jobs`.
- Tenant settings stay in `backend/config/tenants/<tenant_id>.yaml`. The API writes these files through validated, atomic replace.
- Vectors stay only in Qdrant.
- Chat and call history stays in memory. No conversations table.
- One worker process claims jobs from the database.

## Consequences

- No database server to run, and every CLI keeps working without the API.
- One source of tenant settings for the CLI, evals, widget and API.
- Rewriting a tenant YAML drops its comments. API-created tenants appear as new files in the repository.
- The YAML write lock is per process, so run one API process.
- Rate limits, chats and voice connections reset on restart.
- Moving to Postgres later needs Alembic and a data copy. See the database follow-ups in `TODO_LATER.md`.

## Alternatives considered

- Tenant and source tables with a YAML fallback. Rejected for now: two sources of tenant settings.
- Postgres. Rejected for a single-machine prototype.
- Redis or Celery for jobs. Rejected: one table and one worker are enough.
