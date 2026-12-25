# 0008. FastAPI async runtime

- Status: Accepted
- Date: 2026-12-25
- Plan ref: A9

## Context

The later API will mix network calls, model inference, and ingestion jobs. Blocking the event loop on model inference would stall voice and chat.

## Decision

Use FastAPI async. Use `asyncio` for network calls, `asyncio.to_thread` for model inference, and a separate worker process for ingestion.

## Consequences

- Phase 5 API and worker call the same library functions as the CLI.
- CPU-bound embedding work must not run on the event loop.

## Alternatives considered

- Sync FastAPI only. Rejected because voice and network I/O need async.
