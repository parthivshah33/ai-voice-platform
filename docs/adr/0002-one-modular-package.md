# 0002. One modular package

- Status: Accepted
- Date: 2026-12-25
- Plan ref: A1

## Context

The product needs ingestion, retrieval, generation, voice, and later an API. Splitting those into microservices would add process and network cost before the pipeline works.

## Decision

Build one Python package, `voicerag`, with separate processes later. Keep module imports one way: `api`, `voice`, `worker` → `ingestion`, `retrieval`, `generation` → `infra` → `core`.

## Consequences

- Local development stays simple.
- Later API and worker processes call the same library functions as the CLI.
- The package must stay modular so a later split remains possible.

## Alternatives considered

- Microservices per pipeline stage. Rejected as too much operational cost for v1.
