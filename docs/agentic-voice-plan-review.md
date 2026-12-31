# Review of the agentic voice prototype plan

**Recommendation — revise the plan before starting Phase 4.** Keep the standalone RAG system, the server-bound tenant, and the same conversation loop for text and voice. Resolve the three speech and history blockers below before connecting live speech.

**Instructions for the receiving agent.** Revise the proposed plan first. Explain how each blocker will be tested. Follow the owner's phase and evaluation approvals in [AGENTS.md](../AGENTS.md). This review by itself authorizes no implementation, paid calls, or formal evaluations.

| Review input | Reference |
| --- | --- |
| Cursor proposal | `agentic_voice_prototype_42861959.plan.md` in the user's `.cursor/plans/` directory. References below use the reviewed revision's line numbers. |
| Product requirements | [Voice prototype brief](voice-prototype-brief.md) and [development plan](<../Voice RAG Agent — Development Plan.md>) |
| Code reviewed | Local `voice-integration` working tree, including the pending embedder change and the local brief |
| Verification | Read the source, unit tests and saved result bundles. Exercised the installed Agno runtime with a fake streaming model and an async tool. No live model, speech, browser or formal eval run. |

## 1. Blockers for the voice prototype

### B1. Preserve the evidence behind a finished answer

**Plan lines 62–68, 143–149 and 171–173.** The proposed tool returns polished text. The agent can see that text in history, but the plan only records retrieved passages for the current turn. The [brief](voice-prototype-brief.md#when-the-agent-searches) requires passage support for factual follow-ups. An answer can omit a detail that was present in the original search results.

Keep the direct RAG stream. Store the associated passages, source IDs, tenant, original question and rewritten question in a bounded record owned by the call. The agent can use a reference to this record. Keep the passage text out of speech. Clear it on disconnect.

| Caller request | Required behavior |
| --- | --- |
| “Hello.” | Direct greeting, zero searches. |
| “How do I open an account?” | Ask one self-contained question and retain the passages that support the answer. |
| “Say that again more slowly.” | Replay the supported wording without a search. For the voice demo, also check that the delivery actually slows down. |
| “What if the account is for a minor?” | If retained passages cover minors, pass those passages to the generator with a self-contained query. Otherwise search again. |
| “You said minors are exempt, right?” | Verify the claim against the evidence. A caller's assertion or an earlier answer alone cannot establish it. |

Record the distinction between reusing passages and replaying an answer. A follow-up can require a generator call even when no new search is necessary.

### B2. Decide which text is safe to speak before sending it to TTS

**Plan lines 68, 143, 173, 225 and 267.** The [existing generator adapter](../backend/src/voicerag/generation/llm.py#L53) forwards every Agno `RunContent` event. In a fake-model probe, an assistant preamble and streamed tool chunks all arrived under that event type. The model could say a company fact before the tool provides evidence. The final run event also contained the accumulated text.

- Give the agent a small set of direct actions for greetings, configured identity, clarification and declines. Use controlled wording for these routes. A prompt by itself cannot guarantee that arbitrary direct text contains no company claims.
- Hold model text until the route is known. On a tool turn, send only the tool's cleaned answer to speech, exactly once. A dedicated tool-to-speech stream is one option if the event stream cannot distinguish the source.
- Apply common and tenant rules to both paths. Review the [generator prompt](../backend/src/voicerag/generation/prompts.py#L8) because direct tool output bypasses a final agent review. Keep the server-selected tenant outside model-controlled arguments.
- Treat a missing tool result, a failed search and a valid refusal as distinct outcomes. Suppress late content from a failed turn and emit at most one recovery message.

**Pass condition.** A fake model first says “The fee is zero,” then requests a tool whose only output is “I don't know.” The speech sink receives exactly the refusal once. Repeat with a tool failure, two requested calls and a direct unsupported claim. Check actual tool execution count and audio output.

### B3. Make interruption and history part of the first demo

**Plan lines 225–226 and 275–278.** The [brief](voice-prototype-brief.md#pipeline-changes) requires discarding late output and retaining only what the caller heard. The plan postpones history repair. The generator can finish while several seconds of audio are still queued.

In the offline probe, closing the outer Agno iterator and then calling `acancel_run()` left the fake async tool active after 80 ms. It closed only after its programmed delay. This is a reproduction of one cleanup sequence. Check other cancellation sequences with the pinned version. [Current cleanup](../backend/src/voicerag/generation/llm.py#L77) calls close before cancellation. [Retrieval](../backend/src/voicerag/retrieval/retrieve.py#L43) runs synchronous work in a thread, so a cancelled await can leave work in progress.

1. Give each call its own session. Give each turn a distinct ID, cancellation signal and owned tasks. Keep the run ID accessible while the run is active.
2. On interruption, invalidate the turn immediately, flush queued audio, signal cancellation and close both the tool and generator streams. Ignore any late search, token, speech or history update belonging to the old turn.
3. Keep generated text separate from confirmed playback. Track the last completed spoken segment. If playback progress is uncertain, omit the uncertain portion and mark the interruption. Verify that Agno's next input excludes the unheard suffix.
4. On disconnect, release session evidence and streams. Keep an application-owned Qdrant client alive for outstanding work and close it on application shutdown.

**Pass condition.** Interrupt during search, after the first text chunk, and after generation finishes while speech is queued. Follow with “What did you just say?” Inspect the next model input and the audio sink. Old audio must never resume. A second call must receive none of the first call's history.

## 2. High-priority engineering changes

| Issue | Suggested change and acceptance check |
| --- | --- |
| **Saved context bypasses tenant checks** · plan 122, 180, 195 | The isolated CLI and generator eval can call [answer()](../backend/src/voicerag/generation/answer.py#L14) directly. Check every chunk's tenant and any supplied tenant config against the bound tenant there. At file load, validate tenant, question, golden ID where applicable, and snapshot version even for empty results. Reject mismatches before any model call. [RetrievalResult](../backend/src/voicerag/core/models.py#L31) needs an enclosing record for this metadata. |
| **Configuration work is incomplete** · plan 141, 175, 227 | Extend [task resolution](../backend/src/voicerag/core/config.py#L448) to accept the agent task. Cover development selection, production provider enforcement and missing keys. Add the optional summary to both [TenantConfig and its loader](../backend/src/voicerag/core/config.py#L367). Test a tenant without the field. Load voice and guardrail settings from YAML. |
| **Changing CLI defaults breaks existing users** · plan 108–126, 177–195 | Preserve the [generation CLI](../backend/src/voicerag/generation/__main__.py#L12) with just tenant and query. Make saved context opt-in. Keep a compatibility wrapper around [reply()](../backend/src/voicerag/generation/reply.py#L14) while callers migrate. Update package exports, tests, README and phase docs together. Preserve cancellation, refusal and split-URL tests. |
| **The voice processor needs a precise input contract** · plan 223–227 | Assemble one complete user turn from final transcript segments. A user aggregator can emit an LLM context frame. Extract only the new caller turn, avoid replaying history into Agno, and ignore partials or duplicate final frames. Test a question split across two final segments. [Pipecat aggregator source](https://github.com/pipecat-ai/pipecat/blob/v1.19.0/src/pipecat/processors/aggregators/llm_response_universal.py) |
| **Dependency compatibility is provisional** · plan 78, 222–235 | Verify the voice extra against the pinned backend, eval extra and target Windows Python environment. Confirm imports, local runner, server-side tenant selection and actual audio input/output with a fixed response. Confirm free speech credit before streaming. [Backend pins](../backend/pyproject.toml) · [Pipecat release metadata](https://pypi.org/project/pipecat-ai/1.19.0/) |
| **Provider failure can stall the call** · plan 143, 225 | Define time limits for search, first text, speech and total turn length. The current [Qdrant client](../backend/src/voicerag/retrieval/retrieve.py#L28) uses a 60-second timeout. Check that a timeout yields a single spoken recovery, the next turn works, and the old answer cannot reappear. |

## 3. Evaluation and measurement

### Preserve the comparison baseline

The [existing collector](../evals/generation/run_eval.py#L61) starts timing before retrieval and calls `reply(tenant_id, query, [])`. Its historical generation score measures end-to-end RAG. Keep the new isolated generator benchmark and record the snapshot hash, split, selected IDs, tenant, embedding model, collection, retrieval settings and prompt hash. A snapshot freezes a retriever's successes and mistakes. Hand-checked passages would answer a different question about generator quality.

- Keep the old `--stage generation` invocation compatible during migration, or provide a clear migration error before any paid work. Use an explicit option for isolated generation. Define where `full` gets its snapshot and avoid silently adding a second paid answer pass.
- Ensure isolated generation never starts an embedder or queries Qdrant. The current [runner](../evals/generation/run_eval.py#L310) initializes the embedder. Replace hard-coded stage names and run IDs in each new report.
- For a fair comparison, use the same questions, tenant, corpus, judge, generator settings and scoring version. Record the agent model, rewritten query and source IDs separately. Compare the original question with the rewrite when an answer changes.

### Score the decisions that affect callers

**Plan lines 192, 267 and 290.** A factual answer without supporting evidence must appear as a grounding failure even when the faithfulness judge cannot run. Report evidence coverage and the denominator of each metric. A valid repeat can use earlier evidence. A greeting needs none.

The [current refusal helper](../evals/generation/metrics.py#L14) treats a skipped generator as a refusal. Track the actual route, whether the agent ran, whether retrieval ran, whether generation ran and whether the spoken outcome was a refusal. Add scripted multi-turn tests alongside the single-question golden set. Keep golden labels unchanged.

### What the saved runs establish

| Measurement | Recorded value | Interpretation |
| --- | ---: | --- |
| [Retrieval median](../evals/results/retrieval-20261230T090634Z/metrics.json) | 2.16 s | Includes embedding, client setup and search. The amount saved by reusing a client requires measurement. |
| [Generation median to first text](../evals/results/generation-20261230T111212Z/metrics.json) | 2.99 s | Includes retrieval. The run did not measure speech playback or agent routing. |
| Faithfulness / answer relevancy / correctness | 0.8968 / 0.9967 / 0.7723 | The first two metrics covered 55 rows each. Correctness covered 56. |
| Retrieval confidence on unanswerable questions | 21 of 21 accepted | [The confidence threshold is unset](../backend/config/retrieval.yaml). A nonempty result passes the gate. |
| Refusals on unanswerable questions | 15 of 21 | Inspect the six unmatched answers individually. Some contain partial declines. [Saved rows](../evals/results/generation-20261230T111212Z/per_query.jsonl) |

Instrument end of caller speech, final transcript, routing decision, retrieval start/end, first generator text, first TTS audio, first playback and interruption. Distinguish server audio delivery from browser playback. Report searches and skipped searches separately. Treat 2–4 seconds to first audio and the proposed delivery schedule as estimates. Record actual model calls and token usage before estimating cost per call.

## 4. Standards and approval scope

- **A6 and A7 both change.** [ADR 0006](adr/0006-agno-for-generation-only.md) limits Agno to generation. [ADR 0007](adr/0007-retrieve-then-one-llm-call.md) requires retrieval first. Describe both changes in the approval request. Retain the original retrieve-first path for comparison. When approved, record the new scope, update the [ADR index](adr/README.md), [decision log](../DECISIONS.md) and development plan dependency rules.
- **Keep the first call small.** Reuse the existing RAG functions and client injection while proving the conversation loop. Defer deleting history APIs and changing eval defaults until the compatibility checks pass.
- **Separate prototype acceptance from Phase 4 completion.** The [brief](voice-prototype-brief.md#after-the-first-call) calls for 10 spoken questions and at least 20 turns, p50/p95 timings, isolation checks and speech comparisons after the first call. Keep these in Phase 4 tracking. Formal evals remain owner-triggered.

## 5. Suggested build order and acceptance checklist

1. **Offline Agno probe.** Fake the provider, use the real pinned runtime, and verify the event sequence, interruption and next-turn context. Resolve blockers B1–B3 in the design.
2. **Fixed-response browser spike.** Resolve dependencies, verify speech credits and test microphone, transcript, playback and interruption. Record the first audio timing.
3. **Text agent over existing RAG.** Bind the tenant on the server. Add evidence reuse, output routing, policy enforcement, timeouts and the same conversation entry point intended for voice.
4. **Voice integration.** Connect the tested conversation path to Pipecat. Verify interruption and disconnect behavior before the live demo.
5. **Evaluation and documentation.** Add isolated stages with fakes, maintain the comparison path and record decisions. Run live acceptance and formal evaluations only within the owner's granted scope.

### Offline regression checks

- [ ] A fabricated preamble, tool status, duplicate completion and stale chunks never reach the speech sink.
- [ ] Two tool requests in a single model response cause at most one actual search. A tool failure cannot become a successful fact.
- [ ] A supported repeat requires zero new searches. An unsupported follow-up triggers a search or an honest clarification.
- [ ] A blocked request bypasses the model and search. The next allowed request succeeds.
- [ ] Mixed-tenant passages, wrong snapshot records and crossed simultaneous sessions fail isolation checks safely.
- [ ] A late result from cancelled retrieval cannot change current audio, evidence or history.
- [ ] The current CLI and comparison path still work. Isolated generation works with retrieval disabled.

### Offline reproduction recipe for the two observed Agno issues

Use the pinned Agno package with telemetry disabled, an in-memory session and a fake model that overrides the async provider stream. Register a streaming tool with the plan's direct-output options. Use event streaming and a unique run ID for each turn.

1. Yield a short assistant preamble, then a tool call. Have the tool yield two distinct text fragments separated by an async delay. Capture event types, content and the next turn's model input. In the review probe the preamble and both tool fragments arrived as run content. A normal completed tool result was available on the next turn.
2. Repeat with a single tool call and no preamble. After the first fragment, close the outer stream and call the agent's async cancellation method. The fake tool should expose a completion signal in its cleanup block. In the review probe it was still running after 80 ms and closed after the scheduled 350 ms delay. For a repeatable regression test, replace the delay with an event controlled by the test and verify the tool exits before releasing the event.
3. Exercise the proposed fix with the same fakes. Assert on what reached the speech sink, which tasks exited and what the next turn received. A successful cancellation return value alone is insufficient.

### Browser demo checks

- [ ] Greet, ask a sourced question, repeat it and ask a follow-up requiring fresh evidence.
- [ ] Ask for a missing fact and for prohibited advice. Verify the two outcomes separately.
- [ ] Interrupt an answer mid-playback, ask a new question, then check history for unheard text.
- [ ] End the call and start another. Verify session isolation and cleanup.
- [ ] Record search choices, source IDs and first-audio timings without persisting caller transcripts.
