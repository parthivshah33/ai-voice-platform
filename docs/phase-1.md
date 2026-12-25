# Phase 1 walkthrough

Phase 1 turns a tenant crawl into searchable vectors from the CLI. No frontend or FastAPI process is required.

## Command

```powershell
python -m voicerag.ingestion --tenant zerodha --from-crawl notebooks/zerodha_crawled_pages.jsonl --variant raw_markdown
```

A live crawl writes a new JSONL under `data/` and does not overwrite the eval corpus:

```powershell
python -m voicerag.ingestion --tenant zerodha --crawl --max-pages 4 --variant raw_markdown
```

## Request flow

1. `__main__.py` loads tenant YAML, `ingestion.yaml`, `embeddings.yaml`, and `.env`.
2. Pages come from `--from-crawl` or from `crawler.py`.
3. `cleaner.py` keeps `raw_markdown` first, strips support chrome and Varsity comments, then unwraps markdown.
4. `chunker.py` splits on headings, merges tiny sections, splits long sections, and dedups per canonical URL.
5. `embedder.py` embeds `context + "\n" + text`. Hugging Face is the default. OpenAI is selected only by `EMBEDDING_PROVIDER=openai`.
6. `vector_store.replace_tenant_chunks()` upserts this tenant, then deletes that tenant's stale points.

## Outputs

New files go under `data/zerodha/`: `chunks.jsonl`, embedding cache, and later crawl JSONL. Notebook artifacts stay in place.

## Config

Chunk size, overlap, crawl limits, and upsert batch come from YAML. Change a trial by editing those files, not the Python constants.
