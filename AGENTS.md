# Agent notes

Current phase: Phase 5 API, jobs database and worker under [ADR 0025](docs/adr/0025-sqlite-keys-jobs-yaml-tenants.md). See [docs/db-design.md](docs/db-design.md) and [docs/phase-5.md](docs/phase-5.md). The Phase 4 latency tables, concurrency and speech-provider comparison are deferred, not finished; they remain open in [docs/phase-4.md](docs/phase-4.md). Formal evals require an explicit owner request. Wait before Phase 6.

Read first:

- [Agno reference notebook](notebooks/agno_agent_rag_poc.ipynb) for Phase 4 dialogue, history and optional tenant search. Production uses `RagSession.search()` and commits history on delivery.

- [Voice RAG Agent — Development Plan.md](Voice%20RAG%20Agent%20%E2%80%94%20Development%20Plan.md) — source of truth. This plan wins if older notes disagree.
- [DECISIONS.md](DECISIONS.md) — chronological decision index.
- [docs/adr/README.md](docs/adr/README.md) — architecture decision records (plan section 3.8).
- [docs/phase-3.md](docs/phase-3.md) — how to run the generation CLI. Read this when asked to run or change generation.
- [docs/phase-2.md](docs/phase-2.md) — how to run retrieval and evals when the owner asks.
- [docs/owner-openai.md](docs/owner-openai.md) — OpenAI billing and `gpt-6-luna` for generation and eval judge.
- [backend/config/llm.yaml](backend/config/llm.yaml) — generation and eval provider/model mapping. `APP_ENV=production` forces OpenAI for those two tasks.

Working rules:

- Build the smallest thing that works. Put later ideas in [TODO_LATER.md](TODO_LATER.md).
- Model structured data with Pydantic v2. Keep YAML loaders and pipeline records as `BaseModel` types.
- Leave crawl output, chunk files, embedding caches, Qdrant data, and golden labels unchanged unless the owner approves. Write new outputs to new paths.
- Keep secrets in `.env`. Never commit them.
- Every pipeline stage must run from the CLI with no frontend and no FastAPI process.
- Tune a component by editing that component's YAML under `backend/config/`.
- Read the cited notebook in plan section 3.7 before implementing or tuning that component.
- Write an ADR before finishing a phase if an architecture choice landed.
- Stop at the end of a phase and wait for owner approval before the next phase, unless the owner already approved continuing.
- Run evals only when the owner asks.

Where to work:

- Package code: `backend/src/voicerag/`
- Config: `backend/config/`
- Tests: `backend/tests/`
- Evals: `evals/`
- Notebooks stay the reference lab: `notebooks/`
