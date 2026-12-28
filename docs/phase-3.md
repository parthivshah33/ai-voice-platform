# Phase 3 walkthrough

Phase 3 adds grounded text answers from the CLI. Generation eval code is in place and parked. This document describes how to run the generation CLI by hand. Do not run evals until the owner has credits and asks for a run.

## Commands

Install the package, then start Qdrant:

```powershell
python -m pip install -e backend
docker compose up -d
```

Fill `backend/config/generation.yaml` `model_id` and the matching API key in `.env`. Switch providers by editing `provider`, `model_id`, `base_url`, and `api_key_env`.

Ask one question:

```powershell
python -m voicerag.generation --tenant zerodha --query "delivery brokerage"
```

Later, after the owner asks, generation evals can run with:

```powershell
python -m pip install -e "backend[eval]"
python -m evals.run_eval --stage generation
```

Unit tests:

```powershell
python -m unittest discover -s backend/tests -t backend
python -m unittest discover -s evals/tests -t .
```

## Request flow

1. `python -m voicerag.generation` loads tenant YAML, `generation.yaml`, `embeddings.yaml`, and `.env`.
2. `reply()` calls `retrieve()` for the tenant query.
3. If `is_confident` is false, `answer()` yields the configured refusal and skips the LLM.
4. Otherwise `build_messages()` fills the shared prompt from tenant YAML and wraps retrieved text as data.
5. `generation/llm.py` streams one agno `OpenAILike` call. Tokens are cleaned to stay speakable.

`answer()` does not retrieve. Voice can later call `retrieve()` and `answer()` separately. History stays a caller-owned `list[Turn]`.

## Config

- `backend/config/generation.yaml`: provider switch, model id, temperature, max tokens, history turns, refusal text.
- `backend/config/tenants/<tenant_id>.yaml`: `display_name` and `policy_lines` for the shared prompt.
- `.env`: `OPENROUTER_API_KEY`, `OPENAI_API_KEY`, or `GENERATION_API_KEY`, selected by `api_key_env`.

The DeepEval judge stays in `evals.yaml` and is a different model from the answer LLM.

## Later owner runs

Judge answers by running the generation CLI. Approve the draft GEval criteria and `evals/generation/behaviour.jsonl` before the first real eval run. Show a time estimate before a full DeepEval pass.
