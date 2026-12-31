# 0024. Chat and voice honor the embedding provider switch

- Status: Accepted
- Date: 2026-12-31
- Plan ref: A5

## Context

[0019](0019-embedding-provider-gemini.md) already selects embeddings with `EMBEDDING_PROVIDER` and keeps a separate Qdrant collection per provider. Ingest, retrieval, and generation already follow that switch. The Phase 4 chat, Streamlit, and voice warmup path still required local Hugging Face embeddings, so a developer could not start those clients with `EMBEDDING_PROVIDER=openai`.

## Decision

Warmup in `local_search` uses the active `EMBEDDING_PROVIDER` for Hugging Face, OpenAI, or Gemini. Hugging Face remains the local and test default. OpenAI uses `text-embedding-3-small` from `embeddings.yaml`. `APP_ENV` still does not override embeddings.

Each provider keeps its own collection. Chat and voice start only after that collection exists and matches the configured vector size.

## Consequences

- Local prototype runs stay on `EMBEDDING_PROVIDER=huggingface` and the existing BGE collection.
- Switching to OpenAI needs `OPENAI_API_KEY` and a full re-embed into `chunks__text_embedding_3_small`. That ingest is still deferred.
- A missing collection fails at warmup with the provider and collection name.

## Alternatives considered

- Keep voice on Hugging Face only. Rejected because online and deployment runs need the OpenAI embedding path.
- Force OpenAI embeddings whenever `APP_ENV=production`. Rejected; [0019](0019-embedding-provider-gemini.md) keeps the embedding switch independent of `APP_ENV`.
