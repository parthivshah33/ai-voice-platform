# Phase 0 walkthrough

Phase 0 only prepared folders, config, and moved existing Qdrant helpers. It added no pipeline logic.

## What a developer does

1. Install the package: `pip install -e backend`.
2. Import `voicerag`.
3. Run the moved tenant-isolation tests.
4. Optionally start Qdrant with `docker compose up -d` and migrate the existing notebook cache with `python backend/scripts/migrate_qdrant.py`.

## How the moved store code flows

`backend/scripts/migrate_qdrant.py` loads the Zerodha chunk file and embedding cache from `notebooks/`. It calls `ensure_collection()` in `voicerag.infra.vector_store`. That helper creates the shared collection if needed, creates a `tenant_id` payload index, and upserts points whose ids are `uuid5(tenant:chunk_id)`. Search tests filter with `tenant_filter()`.

## Config

Component YAML files under `backend/config/` hold notebook-derived knobs. Secrets and `EMBEDDING_PROVIDER` belong in `.env`. Phase 0 did not load those files from pipeline code yet.

## Golden set

`notebooks/golden/` was copied to `evals/golden/` and checked with SHA-256. The notebook copy stays until the owner approves removal.
