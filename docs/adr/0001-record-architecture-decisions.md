# 0001. Record architecture decisions

- Status: Accepted
- Date: 2026-12-25
- Plan ref: A17

## Context

The owner needs a readable history of architecture choices for interviews, reviews, and later phases. `DECISIONS.md` is a chronological index. It is a poor place for the full story of each choice.

## Decision

Keep Architecture Decision Records in `docs/adr/`. Write one ADR per significant decision. Update the index in the same change. Link each ADR from `DECISIONS.md`. Supersede records instead of rewriting history.

## Consequences

- Later phases must add or update ADRs before they stop.
- Tiny refactors stay out of this folder.
- DEFAULT and OPEN plan items get an ADR only after the owner decides.

## Alternatives considered

- Keep only `DECISIONS.md`. Rejected because it does not give interview-ready context.
- Use the shorter in-repo skill template. Rejected because the development plan requires Context, Decision, Consequences, and Alternatives.
