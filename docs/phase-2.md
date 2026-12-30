# Phase 2 walkthrough

Phase 2 adds dense tenant retrieval and eval wiring. This document describes how to run those commands. The code landed without live retrieval, DeepEval, or pytest runs.

## Commands

Install the package, then start Qdrant:

```powershell
python -m pip install -e backend
docker compose up -d
```

Smoke one query:

```powershell
python -m voicerag.retrieval --tenant zerodha --query "delivery brokerage"
```

Install the eval extra before judged metrics:

```powershell
python -m pip install -e "backend[eval]"
```

Retrieval evals on the configured split:

```powershell
python -m evals.run_eval --stage retrieval
```

A small random smoke run (does not rewrite golden labels):

```powershell
python -m evals.run_eval --stage retrieval --sample 5
```

Operational metrics only, with no judge calls:

```powershell
python -m evals.run_eval --stage retrieval --skip-deepeval
```

Unit tests, when you want to run them:

```powershell
python -m unittest discover -s backend/tests -t backend
python -m unittest discover -s evals/tests -t .
```

`evals/tests` needs the repository root on `PYTHONPATH` if you invoke files directly. `python -m evals.run_eval` already adds the repo root and `backend/src`.

## Request flow

1. `python -m voicerag.retrieval` loads tenant YAML, `retrieval.yaml`, `embeddings.yaml`, and `.env`.
2. `retrieve()` embeds the query with `embed_query()` (BGE query prefix on the Hugging Face backend).
3. `search_tenant()` calls Qdrant `query_points` with the `tenant_id` filter and `limit=top_k`.
4. Hits become `ScoredChunk` rows. `confidence.py` sets `is_confident` from `confidence_threshold`.
5. Eval code loads goldens through the column map in `evals.yaml`, calls the same `retrieve()`, then scores DeepEval Contextual Recall and Contextual Precision. Contextual Relevancy stays implemented and is commented out in `evals.yaml`.

MMR and the reranker are not used in this phase. `quote_recall` and nDCG are not implemented. Current `retrieval.yaml` uses `top_k: 5`.

## Confidence gate

- No hits: `is_confident` is false.
- `confidence_threshold: null`: true when any chunk is returned.
- Numeric threshold: true when the top similarity score is at least that value.

Retrieved chunks stay in the result even when `is_confident` is false, so evals can still score context.

## Golden column map

Eval code reads canonical fields (`golden_id`, `tenant_id`, `input`, `expected_output`, `answerable`, `split`). The file column names live in `backend/config/evals.yaml`. If the golden schema is renamed, change that map. Do not edit metric code.

## Outputs

Eval runs write `evals/results/<run_id>/config.json`, `metrics.json`, `per_query.jsonl`, and `run.log`. The same timestamped progress lines also go to stderr: query index, `golden_id`, latency, and running judge token counts. `metrics.json` includes judge token usage when the OpenAI judge ran. Golden label files are not rewritten.

## Pass thresholds

`thresholds` in `backend/config/evals.yaml` sets an optional pass mark from 0 to 1 for each DeepEval metric. `null` reports scores only. With a number, each score in `per_query.jsonl` gets `threshold` and `passed` (`score >= threshold`), and `metrics.json` adds `threshold`, `passed`, `failed`, and `pass_rate`. `config.json` records the thresholds used. Pass thresholds only report results and are separate from `confidence_threshold`.

## Later owner runs

After a baseline, tune `top_k` (`2, 3, 5, 7`) and `confidence_threshold` in `retrieval.yaml` on the dev split. Run the test split once at the end. Then record the chosen setup in `DECISIONS.md` and a retrieval-stack ADR.

Show a time and cost estimate before a full DeepEval pass. Read `evals/judge_cost_notes.md` first. The development judge is OpenAI `gpt-6-luna` with `reasoning_effort: low` from `llm.yaml` and needs `OPENAI_API_KEY`. Judge reasons are off. `APP_ENV=production` forces the OpenAI eval judge.
