# Phase 1 walkthrough

Phase 1 turns a tenant crawl into searchable vectors from the CLI. No frontend or FastAPI process is required.

## Command

Default: crawl the tenant site, then chunk, embed, and upsert in one command:

```powershell
python -m voicerag.ingestion --tenant zerodha --variant raw_markdown
```

Replay an existing crawl without crawling again:

```powershell
python -m voicerag.ingestion --tenant zerodha --from-crawl data/zerodha/crawled_pages.jsonl --variant raw_markdown
```

Fresh local and vector state before a full re-run. `--purge` and `--purge-only` delete only this tenant's files and Qdrant points; other tenants stay in the shared collection:

```powershell
python -m voicerag.ingestion --tenant zerodha --purge-only
docker compose up -d
python -m voicerag.ingestion --tenant zerodha
```

## Request flow

1. `__main__.py` loads tenant YAML, `ingestion.yaml`, `embeddings.yaml`, and `.env`.
2. Pages come from `--from-crawl` or from `crawler.py`. The crawler is tenant-agnostic: tenant YAML supplies seeds and allow-listed hosts, and `ingestion.yaml` supplies generic skip rules.
3. `cleaner.py` keeps `raw_markdown` first, strips support chrome and Varsity comments, then unwraps markdown.
4. `chunker.py` splits on headings, merges tiny sections, splits long sections, and dedups per canonical URL.
5. `embedder.py` embeds `context + "\n" + text`. Hugging Face is the default. `EMBEDDING_PROVIDER` may be `huggingface`, `openai`, or `gemini`. `APP_ENV` does not change the embedder.
6. `vector_store.replace_tenant_chunks()` upserts this tenant, then deletes that tenant's stale points.

## Outputs

New files go under `data/zerodha/`: `chunks.jsonl`, embedding cache, and later crawl JSONL. Notebook artifacts stay in place.

## Config

Chunk size, overlap, crawl limits, and upsert batch come from YAML. Change a trial by editing those files, not the Python constants.
