# 0022. Let Agno manage dialogue and search tenant passages

- Status: Accepted
- Date: 2026-12-31
- Plan refs: A6 and A7
- Supersedes [0021](0021-conversation-over-rag.md) for conversation

## Context

The action router required a new standalone question for each search. Its word checks rejected natural follow-ups. A second model selected exact excerpts, which excluded grounded paraphrases. The [Agno notebook](../../notebooks/agno_agent_rag_poc.ipynb) demonstrates conversational search with recent history.

## Decision

Give each CLI chat, Streamlit chat or WebRTC call one Agno agent and one in-memory session. Use the agent task in `llm.yaml` and the OpenAI Responses adapter. Bind the server-selected tenant and warmed `RagSession.search` before the first turn. Agno can request a search using just a query. It can reuse recent tool passages and speak in its own words under the tenant's policies.

Buffer each run through completion. Release only the final assistant answer after speech cleanup and output checks. Commit the exchange and its tool messages to Agno history after delivery. Discard interrupted turns and clear the session on disconnect. Browser playback remains a server-side estimate.

## Consequences

Greetings and repeats can skip retrieval. A search can require multiple model requests. The prompt governs grounding, so the owner must check factual support, missing information and policy responses. Waiting for the whole reply adds time before speech begins.

Standalone generation, RAG and their evaluations retain the retrieve-first prompt for comparison. Qdrant and the embedding pipeline stay under the existing retrieval package.

## Alternatives considered

Repairing the rewrite checks would keep the action router and excerpt selection. A custom tool would duplicate Agno's built-in search interface. Automatic history writes can store a reply before the caller hears it.
