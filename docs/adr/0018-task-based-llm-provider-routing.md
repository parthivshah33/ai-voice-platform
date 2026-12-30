# 0018. Task-based LLM provider routing

- Status: Accepted
- Date: 2026-12-29
- Plan ref: A6, A11, A15, A16, Phase 3
- Supersedes: 0010 (judge host lock), 0017 (OpenAILike as the only adapter)

## Context

The owner can call Groq, Gemini, OpenAI, and OpenRouter. Groq and OpenRouter are useful for cheap tests and often rate-limit. OpenAI has prepaid credit and is the production host. Gemini needs a native client. Generation and eval should be able to use different providers without code changes. Production must not silently call a non-OpenAI answer model or judge.

## Decision

Put providers and task maps in `backend/config/llm.yaml`.

- Tasks: `generation` (answer LLM) and `eval` (DeepEval judge). Each task names a provider and model id.
- Providers `groq`, `openai`, and `openrouter` use agno `OpenAILike` for generation.
- Provider `gemini` uses agno `Gemini`. Pass `GEMINI_API_KEY` explicitly; do not rely on `GOOGLE_API_KEY`.
- DeepEval cannot use agno classes. The eval judge uses DeepEval `OpenAIModel` for OpenAI-compatible hosts and DeepEval `GeminiModel` for Gemini.
- `APP_ENV=production` ignores the development task map and uses the `production` blocks. Those blocks must name `openai`.
- `generation.yaml` keeps temperature, max tokens, history turns, and refusal text only.
- Timeout, retry, and fallback fields load from `llm.yaml` and are not applied yet.

Keep the Phase 3 seams from 0017: retrieve then one LLM call, only `generation/llm.py` imports agno, `answer()` stays a cancellable stream.

## Consequences

- Switching a development provider is a YAML edit plus the matching `.env` key.
- The judge stays a different model from the answer LLM.
- A11 stays OPEN until the owner confirms the production model ids.
- Changing the development judge no longer needs a new adapter; production still forces OpenAI.

## Alternatives considered

- Keep one flat provider block in `generation.yaml`. Rejected because generation and eval need separate maps.
- Call Gemini through its OpenAI-compatible endpoint. Rejected because the owner asked for the native Gemini client.
- Force embeddings to OpenAI in production. Rejected because large-client OpenAI embeds are costly; see 0019.
