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

Operational metrics only, with no judge calls:

```powershell
python -m evals.run_eval --stage retrieval --skip-deepeval
```

Quote drift against the eval crawl:

```powershell
python -m evals.retrieval.check_drift --split all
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
5. Eval code loads goldens through the column map in `evals.yaml`, calls the same `retrieve()`, then scores DeepEval Contextual Recall, Contextual Precision, and Contextual Relevancy.

MMR and the reranker are not used in this phase. `quote_recall` and nDCG are not implemented.

## Confidence gate

- No hits: `is_confident` is false.
- `confidence_threshold: null`: true when any chunk is returned.
- Numeric threshold: true when the top similarity score is at least that value.

Retrieved chunks stay in the result even when `is_confident` is false, so evals can still score context.

## Golden column map

Eval code reads canonical fields (`input`, `expected_output`, `answerable`, `split`, `statements[].quote`). The file column names live in `backend/config/evals.yaml`. If the golden schema is renamed, change that map. Do not edit metric code.

## Outputs

Eval runs write `evals/results/<run_id>/config.json`, `metrics.json`, and `per_query.jsonl`. Drift checks write `evals/results/<run_id>/drift.json`. Golden label files are not rewritten.

## Later owner runs

After a baseline, tune `top_k` (`2, 3, 5, 7`) and `confidence_threshold` in `retrieval.yaml` on the dev split. Run the test split once at the end. Then record the chosen setup in `DECISIONS.md` and a retrieval-stack ADR.

Show a time estimate before a full DeepEval pass. The judge is OpenRouter `z-ai/glm-5.3:free` and needs `OPENROUTER_API_KEY`.
