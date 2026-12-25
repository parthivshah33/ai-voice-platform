# Decisions

Chronological index. Full narratives live in `docs/adr/`.

| Date | ID | Decision | ADR |
| --- | --- | --- | --- |
| 2026-12-25 | A1 | One modular package `voicerag`, not microservices. DECIDED. | [0002](docs/adr/0002-one-modular-package.md) |
| 2026-12-25 | A2 | Python `pyproject.toml` with a lockfile (`uv`). DEFAULT. `uv` was installed during Phase 0 and `backend/uv.lock` was written. `pip install -e backend` still works. | — |
| 2026-12-25 | A3 | Qdrant server in Docker, image v1.20.3. DECIDED. | [0003](docs/adr/0003-qdrant-in-docker.md) |
| 2026-12-25 | A4 | One shared collection, `tenant_id` filter and payload index with `is_tenant=true`. DECIDED. | [0004](docs/adr/0004-shared-collection-tenant-filter.md) |
| 2026-12-25 | A5 | Embeddings via `EMBEDDING_PROVIDER`: `huggingface` non-production, `openai` production. DECIDED. | [0005](docs/adr/0005-embedding-provider-switch.md) |
| 2026-12-25 | A6 | agno 3.3.5 for generation only. DECIDED. | [0006](docs/adr/0006-agno-for-generation-only.md) |
| 2026-12-25 | A7 | Retrieve first, then one LLM call. DECIDED. | [0007](docs/adr/0007-retrieve-then-one-llm-call.md) |
| 2026-12-25 | A8 | Pipecat 1.19.0 for voice, starting with `SmallWebRTCTransport`. DEFAULT. | — |
| 2026-12-25 | A9 | FastAPI async; `asyncio.to_thread` for model inference; separate ingestion worker. DECIDED. | [0008](docs/adr/0008-fastapi-async.md) |
| 2026-12-25 | A10 | Next.js frontend after the backend; CLI remains supported. DECIDED. | [0009](docs/adr/0009-cli-remains-after-dashboard.md) |
| 2026-12-25 | A11 | OpenAI embedding variant, answer LLM, STT, TTS, reranker. OPEN. | — |
| 2026-12-25 | A12 | Application database. OPEN until Phase 5. | — |
| 2026-12-25 | A13 | RAG evaluation uses DeepEval. DECIDED. | [0010](docs/adr/0010-deepeval-openrouter-judge.md) |
| 2026-12-25 | A14 | CLI-first operation for every pipeline stage. DECIDED. | [0011](docs/adr/0011-cli-first-operation.md) |
| 2026-12-25 | A15 | One config YAML per component. DECIDED. | [0012](docs/adr/0012-one-config-file-per-component.md) |
| 2026-12-25 | A16 | DeepEval judge is OpenRouter `z-ai/glm-5.3:free`. DECIDED. | [0010](docs/adr/0010-deepeval-openrouter-judge.md) |
| 2026-12-25 | A17 | Maintain `docs/adr/` as decisions land. DECIDED. | [0001](docs/adr/0001-record-architecture-decisions.md) |
| 2026-12-25 | — | Canonical golden copy is `evals/golden/`; `notebooks/golden/` stays until removal is approved. Assumption: owner will approve later. | [0013](docs/adr/0013-canonical-golden-dataset.md) |
| 2026-12-25 | — | Owner kept working-tree deletions of `AGENT_PROJECT_CONTEXT.md`, `embedding_gpu.py`, `golden_dataset_muse/`, and `skills-lock.json`. `check_gpu.py` was ported from git history. | — |
| 2026-12-25 | Phase 1 | Ingestion CLI ports notebook crawl/chunk/BGE upsert. Hugging Face parity: 1009 chunk ids and min cosine 0.99955 vs the existing cache. New outputs go under `data/`. | [0014](docs/adr/0014-block-unsafe-crawl-urls.md) |
| 2026-12-25 | A4 follow-up | Live Qdrant `tenant_id` index now uses `is_tenant=true`. Collection was not dropped. | [0004](docs/adr/0004-shared-collection-tenant-filter.md) |
