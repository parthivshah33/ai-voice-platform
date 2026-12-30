# 0019. Embedding providers include Gemini

- Status: Accepted
- Date: 2026-12-29
- Plan ref: A5
- Supersedes: 0005

## Context

0005 selected embeddings only with `EMBEDDING_PROVIDER` and treated OpenAI as the production embedder. The owner now also has Gemini embeddings. Large client sites would make OpenAI embeds costly, so production must not force OpenAI vectors. Hugging Face remains the local default and the golden-parity path.

## Decision

Keep `EMBEDDING_PROVIDER` as the only embedding switch. Allowed values: `huggingface`, `openai`, `gemini`. `APP_ENV` does not override embeddings.

- `huggingface`: local BGE, non-production default, golden parity.
- `openai`: OpenAI embeddings API, `text-embedding-3-small` unless A11 changes it.
- `gemini`: Gemini embeddings API, default `gemini-embedding-2` at 768 dimensions.

For text retrieval, Embedding 2 uses Google's question-answering query prefix
and the title/text document format. The API's `task_type` is unsupported for
Embedding 2. Embedding 001 uses `RETRIEVAL_QUERY` and `RETRIEVAL_DOCUMENT`
instead. See [Google's embedding guidance](https://ai.google.dev/gemini-api/docs/embeddings#task-types-embeddings-2).

Each provider keeps its own collection name and vector size. Never mix providers in one Qdrant collection. A switch needs a full re-embed.

## Consequences

- Production LLM routing and embedding choice are independent.
- Gemini ingest needs `GEMINI_API_KEY` and a new collection.
- The prefixed Embedding 2 collection has a new name. Re-embed documents before
  querying it if an earlier unprefixed collection exists.
- Hugging Face parity still applies only to the local BGE cache.

## Alternatives considered

- Force OpenAI embeddings whenever `APP_ENV=production`. Rejected because of embed cost on large client corpora.
- Use Gemini embeddings through an OpenAI-compatible wrapper. Rejected; the Gemini embeddings API is the native path.
