# Phase 3 walkthrough

Phase 3 adds grounded text answers from the CLI. Generation eval code is in place and parked. This document describes how to run the generation CLI by hand. The owner has OpenAI prepaid credit (see [owner-openai.md](owner-openai.md)). Do not run evals until the owner asks for a run.

## Commands

Install the package, then start Qdrant:

```powershell
python -m pip install -e backend
docker compose up -d
```

Set the generation task in `backend/config/llm.yaml` and the matching API key in `.env`. Switch providers by editing `tasks.generation.provider` and `model_id`. `APP_ENV=production` forces the OpenAI production block.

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

1. `python -m voicerag.generation` loads tenant YAML, `llm.yaml`, `generation.yaml`, `embeddings.yaml`, and `.env`.
2. `reply()` calls `retrieve()` for the tenant query.
3. If `is_confident` is false, `answer()` yields the configured refusal and skips the LLM.
4. Otherwise `build_messages()` fills the shared prompt from tenant YAML and wraps retrieved text as data.
5. `generation/llm.py` streams one agno call: `OpenAILike` for Groq, OpenAI, and OpenRouter; native `Gemini` for Gemini. Tokens are cleaned to stay speakable.

`answer()` does not retrieve. Voice can later call `retrieve()` and `answer()` separately. History stays a caller-owned `list[Turn]`.

## Config

- `backend/config/llm.yaml`: providers, generation/eval task maps, production OpenAI lock, resilience stubs.
- `backend/config/generation.yaml`: temperature, max tokens, history turns, refusal text.
- `backend/config/tenants/<tenant_id>.yaml`: `display_name` and `policy_lines` for the shared prompt.
- `.env`: `APP_ENV`, `GROQ_API_KEY`, `GEMINI_API_KEY`, `OPENAI_API_KEY`, `OPENROUTER_API_KEY`.

The DeepEval judge is the `eval` task in `llm.yaml`. Both generation and eval use OpenAI `gpt-6-luna` with low reasoning in the current config.

## Generation eval settings

These live in `backend/config/evals.yaml` and apply to every tenant.

- `thresholds`: optional pass mark per metric, as described in [phase-2.md](phase-2.md).
- `geval_correctness`: fixed evaluation steps and a five-level rubric for correctness. Levels 0 to 4 become scores 0, 0.25, 0.5, 0.75, and 1, so a threshold of `0.75` passes "Mostly correct" and above. Correctness ignores extra details that agree with the expected answer.
- `generation_eval.penalize_ambiguous_claims`: when true, faithfulness penalizes claims the retrieved text does not support. DeepEval checks claims against facts it extracts from that text, so a valid claim can fail if extraction missed it.
- `generation_eval.max_answer_words`: longer answers are flagged `too_long`. The flag does not change scores.
- `generation_eval.max_consecutive_errors`: the run stops early after this many questions in a row have an error.

A refusal on an answerable question skips faithfulness and answer relevancy and gets correctness `0` without a judge call. Only the exact `refusal_text` or a skipped LLM call counts as a refusal.

## Generation eval outputs

- `config.json` is written first and includes the thresholds, rubric, model settings, and hashes of the prompt template and tenant policy lines.
- `answers.jsonl` and `per_query.jsonl` grow as the run proceeds. Each row has the question and expected answer. Faithfulness and answer relevancy list `failed_checks`.
- `metrics.json` includes p50 and p95 time to first token for answers that called the LLM. This time includes retrieval.
- A failed answer or metric is saved with an `error` field and left out of the averages. `errors` in `metrics.json` summarizes them, and the CLI exits with code 1. If answering stops early, no judge scoring runs. Stopped runs cannot be resumed.

## Later owner runs

Judge answers by running the generation CLI. Approve the draft GEval rubric and `evals/generation/behaviour.jsonl` before the first real eval run. Start with a small sample such as `--sample 10 --seed 42`, because the first four dev questions are unanswerable. Show a time estimate before a full DeepEval pass. A generation eval writes the same `run.log` progress file as retrieval eval.

## Related voice prototype

The default CLI still retrieves live passages. Use an optional --context file for frozen passages. See [phase 4](phase-4.md) for the standalone RAG, conversation, and speech commands.
