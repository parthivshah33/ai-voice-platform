# 0012. One config file per component

- Status: Accepted
- Date: 2026-12-25
- Plan ref: A15

## Context

Notebook experiments already explored crawl limits, chunk size, BGE settings, and search `k`. Those tunables should be editable without code changes.

## Decision

Keep one YAML file per component under `backend/config/`. Secrets and `EMBEDDING_PROVIDER` live in `.env`. Load order is component YAML, tenant YAML, `.env`, then optional CLI flags. Each YAML comments the notebook or plan section to read first.

## Consequences

- Trial parameters must not be buried in code.
- CLI, API, worker, evals, and dashboard load the same files.

## Alternatives considered

- Hard-code notebook constants in Python. Rejected because the owner tunes components by editing config.
