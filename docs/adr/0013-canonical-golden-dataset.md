# 0013. Canonical golden dataset location

- Status: Accepted
- Date: 2026-12-25
- Plan ref: none (development plan section 3.2 and Phase 0)

## Context

The golden eval set lived in `notebooks/golden/` while the project was a notebook lab. The restructured repo keeps eval assets under `evals/`. The owner has not yet approved deleting the notebook copy.

## Decision

Copy `notebooks/golden/` to `evals/golden/` and treat `evals/golden/` as the canonical eval location. Leave `notebooks/golden/` in place until the owner approves removal. For corpus identity, `evals/golden/MANIFEST.json` and `DATA_CARD.md` override notebooks.

## Consequences

- Phase 2 evals read `evals/golden/`.
- Both copies must stay byte-identical until the notebook copy is removed.
- `notebooks/golden/queries.jsonl` remains tracked.

## Alternatives considered

- Move the golden set and delete the notebook copy immediately. Rejected until the owner approves removal.
- Keep goldens only under notebooks. Rejected because the target layout puts evals in `evals/`.
