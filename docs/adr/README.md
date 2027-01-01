# Architecture Decision Records

This folder records why the system looks the way it does. Format follows Michael Nygard: short, dated, and immutable. When a decision changes, add a new ADR and mark the old one `Superseded by NNNN`.

## Numbering

- `NNNN` is zero-padded and monotonic.
- One decision per file: `NNNN-short-kebab-title.md`.
- Related plan IDs may share one ADR when they are one story.

## Template

```markdown
# NNNN. Title

- Status: Accepted
- Date: YYYY-MM-DD
- Plan ref: A#

## Context

## Decision

## Consequences

## Alternatives considered
```

## Index

| Number                                              | Title                                              | Status             | Date       | Plan IDs                   |
| --------------------------------------------------- | -------------------------------------------------- | ------------------ | ---------- | -------------------------- |
| [0001](0001-record-architecture-decisions.md)       | Record architecture decisions                      | Accepted           | 2026-12-25 | A17                        |
| [0002](0002-one-modular-package.md)                 | One modular package                                | Accepted           | 2026-12-25 | A1                         |
| [0003](0003-qdrant-in-docker.md)                    | Qdrant server in Docker                            | Accepted           | 2026-12-25 | A3                         |
| [0004](0004-shared-collection-tenant-filter.md)     | Shared collection with tenant filter               | Accepted           | 2026-12-25 | A4                         |
| [0005](0005-embedding-provider-switch.md)           | Embedding provider switch                          | Superseded by 0019 | 2026-12-25 | A5                         |
| [0006](0006-agno-for-generation-only.md)            | Agno for generation only                           | Superseded by 0021 | 2026-12-25 | A6                         |
| [0007](0007-retrieve-then-one-llm-call.md)          | Retrieve first, then one LLM call                  | Superseded by 0021 | 2026-12-25 | A7                         |
| [0008](0008-fastapi-async.md)                       | FastAPI async runtime                              | Accepted           | 2026-12-25 | A9                         |
| [0009](0009-cli-remains-after-dashboard.md)         | CLI remains after the dashboard                    | Accepted           | 2026-12-25 | A10                        |
| [0010](0010-deepeval-openrouter-judge.md)           | DeepEval with OpenRouter judge                     | Superseded by 0018 | 2026-12-25 | A13, A16                   |
| [0011](0011-cli-first-operation.md)                 | CLI-first operation                                | Accepted           | 2026-12-25 | A14                        |
| [0012](0012-one-config-file-per-component.md)       | One config file per component                      | Accepted           | 2026-12-25 | A15                        |
| [0013](0013-canonical-golden-dataset.md)            | Canonical golden dataset location                  | Accepted           | 2026-12-25 | —                          |
| [0014](0014-block-unsafe-crawl-urls.md)             | Block unsafe crawl URLs                            | Accepted           | 2026-12-25 | Phase 1                    |
| [0015](0015-generic-tenant-crawler.md)              | Generic tenant crawler                             | Accepted           | 2026-12-26 | Phase 1                    |
| [0016](0016-configurable-golden-column-map.md)      | Configurable golden column map                     | Accepted           | 2026-12-26 | Phase 2                    |
| [0017](0017-openai-compatible-answer-llm.md)        | OpenAI-compatible answer LLM                       | Superseded by 0018 | 2026-12-28 | A6, A7, A11, Phase 3       |
| [0018](0018-task-based-llm-provider-routing.md)     | Task-based LLM provider routing                    | Accepted           | 2026-12-29 | A6, A11, A15, A16, Phase 3 |
| [0019](0019-embedding-provider-gemini.md)           | Embedding providers include Gemini                 | Accepted           | 2026-12-29 | A5                         |
| [0020](0020-slim-golden-openai-luna-judge.md)       | Slim golden dataset and Luna judge                 | Accepted           | 2026-12-30 | A13, A16                   |
| [0021](0021-conversation-over-rag.md)               | Standalone RAG and conversational routing          | Superseded by 0022 | 2026-12-31 | A6, A7                     |
| [0022](0022-agentic-conversation.md)                | Agno dialogue with tenant search                   | Accepted           | 2026-12-31 | A6, A7                     |
| [0023](0023-iframe-embed-pipecat-client.md)         | Iframe embed with Pipecat client                   | Accepted           | 2026-12-31 | visitor widget, A8, A10    |
| [0024](0024-chat-voice-honor-embedding-provider.md) | Chat and voice honor the embedding provider switch | Accepted           | 2026-12-31 | A5                         |
| [0025](0025-sqlite-keys-jobs-yaml-tenants.md)       | SQLite for keys and jobs, YAML for tenants         | Accepted           | 2027-01-01 | A12, A9, A14, A18          |
