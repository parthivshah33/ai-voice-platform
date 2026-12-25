# 0011. CLI-first operation

- Status: Accepted
- Date: 2026-12-25
- Plan ref: A14

## Context

Ingestion, retrieval, generation, and evals must be runnable during development without FastAPI or a dashboard.

## Decision

Give each stage a CLI entry point that runs with Qdrant and models only. Later API, worker, evals, and dashboard call the same library functions.

## Consequences

- `python -m voicerag.ingestion` is the Phase 1 operator path.
- A frontend process is never required to test a pipeline stage.

## Alternatives considered

- API-only operation. Rejected because it would block local pipeline work.
