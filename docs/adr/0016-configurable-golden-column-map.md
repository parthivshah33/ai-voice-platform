# 0016. Configurable golden column map

- Status: Accepted
- Date: 2026-12-26
- Plan ref: Phase 2

## Context

Phase 2 evals read `evals/golden/queries.jsonl`. The owner may later rename columns. Hard-coding `input` or `split` in metric code would force a rewrite for every schema change.

## Decision

Keep a canonical golden record inside eval code. Map file columns to those canonical names in `backend/config/evals.yaml`. Loaders fail if a mapped column is missing. Extra file columns are ignored. Metric code never reads raw file keys.

The working golden file uses six columns: `golden_id`, `tenant_id`, `input`, `expected_output`, `answerable`, and `split`.

## Consequences

- A golden schema change is a YAML edit plus a loader test.
- Retrieval quality scores come from DeepEval.
- A later database-backed golden store can reuse the same canonical record and column map. Phase 2 does not add an application database.

## Alternatives considered

- Hard-code the current `queries.jsonl` keys. Rejected because the owner expects the schema to change.
- One adapter class per dataset version. Rejected as heavier than a column map for this repo.
