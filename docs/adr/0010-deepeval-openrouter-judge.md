# 0010. DeepEval with OpenRouter judge

- Status: Superseded by 0018
- Date: 2026-12-25
- Plan ref: A13, A16

## Context

Retrieval and generation need judged RAG metrics. A custom judge framework would duplicate DeepEval. The judge LLM should stay free during development and stay separate from the answer LLM.

## Decision

Use DeepEval for LLM-judged RAG metrics. Configure the judge as OpenRouter `z-ai/glm-5.3:free` through an OpenAI-compatible client (`OPENROUTER_API_KEY`, base URL `https://openrouter.ai/api/v1`). Keep DeepEval in `evals/` only. `voicerag` must not import `deepeval`. Record the judge model id and `deepeval` version in every result bundle.

## Consequences

- Phase 2 adds DeepEval as an eval extra, not as a runtime dependency of `voicerag`.
- Custom metrics such as `quote_recall@k` stay outside DeepEval contextual scores.
- Changing the judge needs owner approval.

## Alternatives considered

- A custom prompt judge. Rejected because the owner chose DeepEval.
- Use the answer LLM as the judge. Rejected because evals must stay independent of generation.
