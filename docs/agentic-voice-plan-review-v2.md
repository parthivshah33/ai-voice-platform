# Agentic voice prototype · second plan review

**Verdict — proceed with the offline tests once Phase 4 is approved. Resolve the answer, history and playback rules below before the live demo.**

Reviewed `agentic_voice_prototype_42861959.plan.md` on `voice-integration`. Line numbers refer to the 419-line revision headed “Agno chooses, the conversation executes.” See the [original review](agentic-voice-plan-review.md) and [voice brief](voice-prototype-brief.md).

The new router records an action and lets the application execute RAG. This removes the earlier ambiguity about which Agno text events should reach speech. Keep that choice, the bounded call evidence, tenant validation in the generator, the compatible CLI and eval defaults, and the A6/A7 decision updates. The original blockers now have proposed fixes. The following cases still need explicit rules.

## 1. Decide support before speaking or saving an answer

**High priority · lines 215, 227, 238–245, 351–352.** The plan labels output as supported without defining a check for support. The gate filters certain unsafe phrases. It can still release an unsupported factual sentence. A hit from the right tenant establishes where the text came from. It cannot establish that the text answers the question.

The current [confidence threshold](../backend/config/retrieval.yaml) accepts any nonempty result. The [refusal helper](../evals/generation/metrics.py#L14) checks normalized equality against [the configured refusal](../backend/config/generation.yaml). The saved [per-question rows](../evals/results/generation-20261230T111212Z/per_query.jsonl) show two concrete cases:

- `g0089` gives a partial explanation before declining. Speech could already have started when the decline arrives.
- `g0092` starts with a decline and then adds a factual statement. Starting the fallback search at the first matching prefix could overlap generation and produce two replies.

**Suggested change.** For the conversation path, require an explicit decision before releasing the first sentence. A small structured result with a status, answer and supporting chunk IDs is one option for the prototype. Validate that all cited IDs belong to the supplied passages. Test the actual support of the answer against the passages separately. A valid ID alone cannot prove a claim. Buffering the short answer for this check adds latency, so measure it. Preserve the historical standalone prompt and eval baseline.

- [ ] Test exact and mixed refusals, split across deltas, and a plausible unsupported answer with a real but irrelevant chunk ID. An uncertain answer must never become replayable evidence.
- [ ] On reuse, finish or cancel the first attempt before starting one fresh search. Once any answer audio has been released, prevent a second answer from starting automatically.
- [ ] Separate `evidence_present` from `support_verified` in the report. Track the attempted route, final route, model calls and fallback reason. A reuse miss followed by search can require **three** model calls.

## 2. Preserve the first turn even if the router never finishes

**High priority · lines 257–274.** Reproduced offline in the pinned Agno runtime with a fake model. Inserting a completed run into a new `InMemoryDb` before its session exists silently skips the write. The next model input contained only the second question. Pre-creating the session preserved the first question and confirmed reply. See the [installed database implementation](../backend/.venv/Lib/site-packages/agno/db/in_memory/in_memory_db.py#L623) if the environment is present.

**Suggested change.** Create the session at call start. Alternatively use the proposed explicit settled-message history from the outset. Single ownership makes cancellation and history repair easier to test. Only store the user's original question and conservatively confirmed reply. Rebuild runtime evidence once per turn.

- [ ] Interrupt the very first router request before the first event. Check the actual input to turn two for the first question exactly once and zero invented assistant text.
- [ ] Release a delayed router write after timeout and again after disconnect. Verify that it cannot restore raw tool messages, overwrite settled history or recreate a closed session.
- [ ] Exercise a new caller turn during the short cleanup wait. Ensure only the current turn can commit its record.

## 3. Define what the server can confirm about speech

**High priority · lines 207, 268, 310, 324, 414.** The prototype tracks audio reaching the server transport. The brief requires history limited to what the caller heard. A safety margin after a server event is an estimate. A paused or delayed browser can miss the end of a sentence even after that margin. Pipecat queues the stop frame after buffered audio and processes it in the transport. [Pipecat output transport](https://github.com/pipecat-ai/pipecat/blob/v1.19.0/src/pipecat/transports/base_output.py#L819-L830)

**Suggested change.** Use distinct delivery states for generated, server-sent and client-confirmed audio. Choose a browser playback acknowledgement if heard-only history is a strict acceptance condition. Otherwise explicitly describe server delivery as the prototype approximation, omit uncertain interrupted segments and leave the heard-only requirement open. The same rule applies to the proposed whole-turn fallback.

- [ ] Simulate a paused client, a disconnect after server delivery and an interruption during the safety margin. An unconfirmed segment must never become confirmed through a stale timer.
- [ ] Track each TTS context against its call, turn and segment. A duplicate, missing or old stop frame must never advance the next segment.

### Deepgram throughput

One `TTSSpeakFrame` per sentence creates a separate speech context. Pipecat completes the context and flushes available audio. Deepgram limits its streaming socket to **20 flushes per 60 seconds**. Frequent short replies and repeats can exhaust that budget. [Pipecat TTS context handling](https://github.com/pipecat-ai/pipecat/blob/v1.19.0/src/pipecat/services/tts_service.py#L1420-L1464) · [Deepgram flush limits](https://developers.deepgram.com/docs/tts-ws-flush)

- [ ] Instrument actual flush count in the spike. Simulate 21 short sentences in a minute with a fake service. Group sentences into fewer speech requests when needed and keep the confirmation unit aligned with the group. Test that a rate-limit warning cannot stall history or the next reply.

## 4. Resolve the remaining contradictions

| Plan lines | Failure case | Required decision or test |
| --- | --- | --- |
| 215, 225, 251 | The caller asks for a repeat after hearing a partial answer, a later refusal or a failed turn. Looking up the latest supported record can replay a different topic. | Track the last delivered reply separately from the evidence cache. Clarify an ambiguous repeat. Test “answer A → refusal B → repeat” and “first sentence → interruption → repeat.” |
| 236, 251, 261, 278 | Timeout invalidates a turn and the gate discards its recovery message. A delayed recovery could also interrupt the next caller request. | Cancel the failed producer and allow one controlled recovery only while that turn still owns the output. Supersede it immediately on new speech. Test timeout racing with interruption. |
| 129, 257, 278 | Loading the embedder at startup binds the application to the configured provider. The brief calls for local embeddings and low-cost preflight. | Verify the active provider and matching collection before warming up. Use the same bound embedder/client for all searches. Test a late thread result after disconnect. |
| 165–170, 238, 286 | The router receives raw website passages and tenant policy in user-role messages. A site passage could contain a fake context delimiter or a routing instruction. | Encode external text as data, validate the action and rewritten question against the original intent, and test hostile text inside a retrieved passage. Reject an unsupported rewrite that changes the subject or drops a key qualifier. |
| 184–199, 316 | The router example omits the explicit telemetry setting used by the [current generator](../backend/src/voicerag/generation/llm.py#L46). | Set `telemetry=False` consistently. Capture normal and failure logs with a distinctive fake transcript and verify that only the intended metadata remains. |
| 339–356 | The agent collector changes, but the [shared scorer](../evals/generation/run_eval.py#L142) still derives refusals from a skipped model and expects retrieval data on each row. | Make scoring stage-aware. Test a greeting, a policy decline, an unsupported direct answer, reuse and a failed search without fabricated retrieval results. Reject incompatible snapshot flags before starting any stage. |

## Recommended next step

Amend the plan's offline probe and voice spike with the checklist above. Keep the live demo conditional on those results. The first prototype and the full Phase 4 checks remain separate milestones.

**Review scope.** I inspected the revised proposal, current source, saved results and pinned dependency behavior. I used a fake model for the history test. The streaming quota comes from the provider documentation. Browser playback, live model tool support, speech quality and costs remain unmeasured. No formal evaluation or paid request ran.
