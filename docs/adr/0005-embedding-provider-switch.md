# 0005. Embedding provider switch

- Status: Superseded by 0019
- Date: 2026-12-25
- Plan ref: A5

## Context

The lab cache and golden parity work use local BGE embeddings. Production should be able to call the OpenAI embeddings API. Mixing those vectors in one collection would make search meaningless.

## Decision

Select the embedder only with `EMBEDDING_PROVIDER`. `huggingface` is non-production and matches `../../notebooks/rag pipelines notebooks/zerodha_embeddings_qdrant.ipynb` (`BAAI/bge-base-en-v1.5`, 768-d, cosine, BGE query prefix on queries only). `openai` is production and defaults to `text-embedding-3-small` (1536-d). Collection name and vector size follow the active provider.

## Consequences

- Hugging Face parity applies only to the local cache and 1009 chunk ids.
- An OpenAI ingest needs a full re-embed into its own collection.
- `OPENAI_API_KEY` is required for the production path.

## Alternatives considered

- Hugging Face everywhere. Rejected because production should not depend on a local GPU model.
- OpenAI everywhere, including local parity. Rejected because the existing cache and golden baselines are BGE.
