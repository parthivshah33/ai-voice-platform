# Owner OpenAI account context

Notes for agents and eval planning.

## Billing

- **Prepaid credit:** USD 5 purchased on 2026-12-29.
- **`OPENAI_API_KEY`** lives in `.env` only. Do not commit it.

## Chat models in this repo

- **Only OpenAI chat model id:** `gpt-6-luna` with `reasoning_effort: low` for generation and eval judge (`backend/config/llm.yaml`).
- **`APP_ENV=production`:** generation and eval judge must use the OpenAI `production.*` blocks in `llm.yaml`. Embeddings stay on `EMBEDDING_PROVIDER`.

## Other hosts used for testing

- Groq free quota is about **10 RPM per model**. Use it for CLI experiments, not as the production lock.
- OpenRouter often rate-limits. Keep it available for optional judge or generation trials if you change `llm.yaml`.
- Gemini uses `GEMINI_API_KEY` and the native Gemini client.

## Free daily usage (shared traffic)

OpenAI may offer **free daily usage on shared traffic** for some platform models. This repo does **not** configure those models for generation or judge calls.

**`gpt-6-luna` is billed at standard rates** against prepaid credit (see `evals/judge_cost_notes.md` for judge estimates). Before a large OpenAI-backed eval, give a rough token/cost estimate.

## Related config

| Component        | File                                                    | Role                                                        |
| ---------------- | ------------------------------------------------------- | ----------------------------------------------------------- |
| LLM routing      | `backend/config/llm.yaml`                               | generation and eval provider/model maps                     |
| Answer LLM knobs | `backend/config/generation.yaml`                        | temperature, max tokens, history, refusal                   |
| Embeddings       | `backend/config/embeddings.yaml` + `EMBEDDING_PROVIDER` | huggingface, openai, or gemini; independent of `APP_ENV`    |
| DeepEval metrics | `backend/config/evals.yaml`                             | splits, metrics, golden map; judge comes from the eval task |

## Agent rules

- Do **not** run generation or full DeepEval passes unless the owner asks.
- Before a large OpenAI-backed eval, give a rough token/cost estimate and note free-tier caps where applicable.
- Do not set `APP_ENV=production` or change the production model ids until the owner requests it.
