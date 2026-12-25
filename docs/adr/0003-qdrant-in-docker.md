# 0003. Qdrant server in Docker

- Status: Accepted
- Date: 2026-12-25
- Plan ref: A3

## Context

The lab already stores Zerodha vectors in Qdrant. Local in-memory Qdrant is useful for tests, but payload indexes and a shared server are needed for real tenant search.

## Decision

Run Qdrant server v1.20.3 in Docker via `compose.yaml`. Bind ports to localhost. Persist data in the named volume `voice-agent-qdrant-data`.

## Consequences

- CLI ingestion and retrieval need Docker Qdrant, not a frontend.
- In-memory Qdrant remains valid for unit tests.
- Image upgrades need a recorded decision.

## Alternatives considered

- Embedded local Qdrant on disk. Rejected because the existing setup already uses the Docker server, and payload indexes need it.
