# Agent notes

Current phase: Phase 2 retrieval and eval **code** is implemented. Live retrieval smoke, DeepEval runs, k/threshold sweeps, and the retrieval-stack ADR wait for the owner. Stop and wait before Phase 3.

Read first:

- [Voice RAG Agent — Development Plan.md](Voice%20RAG%20Agent%20%E2%80%94%20Development%20Plan.md) — source of truth. This plan wins if older notes disagree.
- [DECISIONS.md](DECISIONS.md) — chronological decision index.
- [docs/adr/README.md](docs/adr/README.md) — architecture decision records (plan section 3.8).
- [docs/phase-2.md](docs/phase-2.md) — how to run retrieval and evals when ready.

Working rules:

- Build the smallest thing that works. Put later ideas in [TODO_LATER.md](TODO_LATER.md).
- Do not edit, move, or delete crawl output, chunk files, embedding caches, Qdrant data, or golden labels without owner approval. Write new outputs to new paths.
- Keep secrets in `.env`. Never commit them.
- Every pipeline stage must run from the CLI with no frontend and no FastAPI process.
- Tune a component by editing that component's YAML under `backend/config/`.
- Read the cited notebook in plan section 3.7 before implementing or tuning that component.
- Write an ADR before finishing a phase if an architecture choice landed.
- Stop at the end of a phase and wait for owner approval before the next phase, unless the owner already approved continuing.

Where to work:

- Package code: `backend/src/voicerag/`
- Config: `backend/config/`
- Tests: `backend/tests/`
- Evals: `evals/`
- Notebooks stay the reference lab: `notebooks/`
