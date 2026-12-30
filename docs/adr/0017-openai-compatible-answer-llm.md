# 0017. OpenAI-compatible answer LLM

- Status: Superseded by 0018
- Date: 2026-12-28
- Plan ref: A6, A7, A11, Phase 3

## Context

Phase 3 needs a grounded text answer path. The answer model is still OPEN (A11). The owner wants to switch OpenRouter, OpenAI, or another OpenAI-compatible host without rewriting generation. Later the product may become a fuller voice agent, and it may or may not use agentic RAG. A6 and A7 still hold for this phase: agno is for generation only, and retrieval happens before one LLM call.

## Decision

Use agno `OpenAILike` as the only answer-LLM adapter. `generation.yaml` selects `provider`, `model_id`, `base_url`, and `api_key_env`. Secrets stay in `.env`.

Keep these seams:

- `retrieve()` stays in `voicerag.retrieval`. Generation does not open Qdrant.
- `answer()` takes already retrieved context and streams tokens. It does not search.
- `build_messages()` is a pure prompt function that voice can reuse.
- Only `generation/llm.py` imports agno.
- `answer()` is a cancellable async iterator so a later voice interrupt can stop the stream.
- Public history stays `list[Turn]`. Agno session history can be added later inside `llm.py`.
- CLI and later evals call `reply()`, which retrieves then answers. Voice can call `retrieve()` and `answer()` separately.

Do not choose the answer model in this ADR. Do not supersede A7 unless the owner later chooses agentic RAG.

## Consequences

- Switching providers is a YAML and `.env` edit.
- The DeepEval judge stays a separate model in `evals.yaml`.
- Generation eval code can be parked until the owner has credits and asks to run it.
- A later Pipecat LLM service can reuse the prompt builder if agno streaming cannot be cancelled.

## Alternatives considered

- Dedicated agno `OpenRouter` and `OpenAIChat` classes. Rejected because one `OpenAILike` adapter covers every OpenAI-compatible host.
- Let the model call a search tool. Rejected for Phase 3 because A7 keeps one retrieve then one LLM call.
