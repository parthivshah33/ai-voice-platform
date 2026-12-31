# 0007. Retrieve first, then one LLM call

- Status: Superseded by [0021](0021-conversation-over-rag.md) for conversation
- Date: 2026-12-25
- Plan ref: A7

## Context

A voice agent needs short latency. Letting the model choose a search tool adds an extra LLM round trip.

## Decision

Retrieve first, then make one LLM call with that context. If retrieval is not confident, skip the LLM and say the agent does not know.

## Consequences

- Voice, text chat, and evals call the same `retrieve()` and `answer()`.
- Query rewriting and tool-using agents stay later work.

## Alternatives considered

- Agent-chosen search tool. Rejected because it adds an LLM round trip.
