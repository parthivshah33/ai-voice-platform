# 0021. Route conversation turns over a standalone RAG pipeline

- Status: Superseded by [0022](0022-agentic-conversation.md) for conversation
- Date: 2026-12-31
- Plan refs: A6 and A7
- Supersedes [0006](0006-agno-for-generation-only.md) and [0007](0007-retrieve-then-one-llm-call.md) for conversation

## Context

A greeting, a replay and a new company fact need different amounts of retrieval and generation. The standalone retrieve-first pipeline gives us a useful comparison. Agno can interleave tool output and introductory model text in the same event stream. Speech can also be interrupted after generation completes.

## Decision

Use Agno to select one typed action. Conversation executes it, holds per-call evidence, and controls which validated text reaches speech. Bind the tenant before registering tools. Keep Agno Knowledge and AgentOS excluded. Keep the original CLI, generation prompt and generation measurement as the baseline.

Use explicit settled exchanges as input to each stateless router invocation. The app owns delivery, cancellation and the decision to commit history. Keep raw tool runs out of that transcript. Use the OpenAI Responses adapter for the router because the smoke request with required tools and the configured reasoning setting failed on Chat Completions. Keep the generator on the existing provider mapping.

## Module boundaries

The router and the conventional generator share model construction through `infra/llm.py` and text cleanup through `core/speakable.py`. Generation preserves its existing import surface. The local client lifecycle is in `infra/local_search.py`. The standalone RAG package has no dependency on the agent or the voice transport.

## Consequences

A factual search usually takes two requests. An unsuccessful attempt to reuse evidence can add one. Validate short cited excerpts before playback. This adds buffering and can increase refusals. The prebuilt client allows a server delivery estimate only. Require client playback confirmation to close the heard-history milestone.

## Alternatives considered

Retrieving before every turn adds a search to greetings and repeats. Streaming the tool through the router exposes preambles. Rewriting Agno database runs after cancellation lost a first-turn write in the offline probe when its session was missing.
