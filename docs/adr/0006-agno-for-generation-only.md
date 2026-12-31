# 0006. Agno for generation only

- Status: Superseded by [0021](0021-conversation-over-rag.md) for conversation
- Date: 2026-12-25
- Plan ref: A6

## Context

Answer generation needs a small agent runtime. Chunking, tenancy, and evals are already owned by this repo. Agno Knowledge and AgentOS would take over those jobs.

## Decision

Use agno 3.3.5 for generation only. Do not use agno Knowledge or AgentOS.

## Consequences

- Retrieval stays in `voicerag.retrieval`.
- Generation receives already retrieved context.
- The agno pin is recorded when generation lands in Phase 3.

## Alternatives considered

- Agno Knowledge for RAG. Rejected because this project owns chunking, tenancy, and evals.
