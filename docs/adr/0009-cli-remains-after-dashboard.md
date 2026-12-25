# 0009. CLI remains after the dashboard

- Status: Accepted
- Date: 2026-12-25
- Plan ref: A10

## Context

A Next.js dashboard is useful later, but development and evals should not wait for a UI.

## Decision

Build the Next.js frontend after the backend. Keep the CLI as a supported way to run every stage after the UI exists. The dashboard is an optional client.

## Consequences

- Phase 6 must not become the only way to ingest, retrieve, generate, or eval.
- Until Phase 6, `frontend/` holds a README only.

## Alternatives considered

- UI-first development. Rejected because the pipeline must be testable without a browser.
