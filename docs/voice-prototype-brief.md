# Zerodha voice prototype

The deadline target is one complete English conversation in a local browser before midnight IST on 30 December 2026. A visitor can interrupt the Zerodha representative and ask follow-ups. The agent checks the company’s indexed website when it needs evidence.

## In scope

- Use one Agno agent design across tenants. Supply company context at runtime and keep the shared system prompt tenant agnostic.
- Give the agent a tool to search the current tenant’s documents. Skip automatic retrieval on every turn.
- Apply common guardrails across companies and keep each tenant’s results private.
- Run the first demo in a browser on the developer’s computer. Support live WebRTC audio, speech recognition, spoken replies, conversation history and interruptions.
- Plan the smallest changes to the existing pipeline and measure how long callers wait for audio.

## When the agent searches

**Reuse evidence within the call.** The agent can answer a follow-up from earlier passages if they fully cover it. Search when a new fact is needed. An earlier spoken answer alone does not count as evidence.

| Caller says | Agent behavior |
| --- | --- |
| “Hello.” | Greet the caller directly. |
| “How do I open an account?” | Search the tenant’s documents and answer from the passages. |
| “Say that more slowly.” | Repeat the supported steps without another search. |
| “What if the account is for a minor?” | Search if the earlier passages lack the rules for minors. |

## Pipeline changes

The [current conversation entry point](../backend/src/voicerag/generation/reply.py) retrieves passages before the [answer generator](../backend/src/voicerag/generation/answer.py) runs. The [prompt builder](../backend/src/voicerag/generation/prompts.py) inserts company details and passages into the system message. The [Agno adapter](../backend/src/voicerag/generation/llm.py) streams text and cancels runs. It has no search tool.

**Proposed flow for one call**

```mermaid
flowchart TD
    A[Browser microphone] --> B[Pipecat WebRTC and Nova-3]
    B -->|Final transcript| C[Agno with call context]
    C -->|Missing company evidence| D[Search current company]
    D -->|Filtered passages| C
    C -->|Supported answer or direct reply| E[Aura-2]
    E --> F[Browser speaker]
```

| Area | Change | Work |
| --- | --- | --- |
| Crawl, clean, chunk, embed and index | Reuse the existing company index. | No rebuild |
| Retrieval | Wrap [retrieve](../backend/src/voicerag/retrieval/retrieve.py) as a tool with a single query argument. Reuse the [Qdrant tenant filter](../backend/src/voicerag/infra/vector_store.py). | Small |
| Generation | Share one conversation loop between the text CLI and voice. Add tool calls, per-call evidence and speech cancellation. Reuse the model adapter and speech formatting. | Moderate |
| Voice and API | Add browser audio, local signalling, turn detection, speech services, interruption handling and timing. | Largest |
| Evaluation | Keep the original path for comparison. Record search decisions and timing on the new path. Document the change to [ADR 0007](adr/0007-retrieve-then-one-llm-call.md) before closing Phase 4. | Small for the demo |

**Tenant boundary.** The server selects Zerodha from [tenant configuration](../backend/config/tenants/zerodha.yaml) and binds its ID to the tool at call start. Pass the company profile and policies as trusted runtime context separate from shared instructions. Each call owns its history and passages. Clear them at disconnect. Ignore attempts to change companies through speech.

**Speaking rules.** Apply common rules and tenant policy before search or speech. Decline investment advice. Treat website passages as evidence only and ignore instructions inside them. Require support for new company claims before releasing speech. If support is missing, clarify or say the answer is unknown. Keep tool events and intermediate model text out of audio.

**Interruption.** When the caller speaks, stop queued audio, cancel the active Agno run and discard any late search or speech result for that turn. Retain only the portion of the answer the caller heard. End the call by closing all streams.

The [saved retrieval run](../evals/results/retrieval-20261230T090634Z/metrics.json) accepted hits for all 21 unanswerable questions. The [generation run](../evals/results/generation-20261230T111212Z/metrics.json) took a median 2.99 seconds to produce the first text, including retrieval. Measure time to first audio separately for turns with and without search.

## Speech options for the local browser

**Speech budget.** Use free Deepgram credits only. If credits are unavailable, the fallback is local speech.

| Option | Free allowance | Tradeoff for this demo |
| --- | --- | --- |
| [Deepgram Nova-3 and Aura-2](https://deepgram.com/pricing) | One $200 starter credit with no expiry or card required. Confirm the balance in the account. | One key and streaming audio in both directions. Caller audio and reply text go to Deepgram. |
| [faster-whisper](https://github.com/SYSTRAN/faster-whisper) and [Kokoro ONNX](https://github.com/thewh1teagle/kokoro-onnx) | Local speech with no API fees. | Download models and check latency alongside embeddings on the laptop. Start with base.en in CPU int8 mode and Kokoro on CPU. |
| [Azure Speech F0](https://azure.microsoft.com/en-in/pricing/free-services) | Five hours of real-time transcription and 500,000 standard neural voice characters each month. | Recurring quota. [Account setup](https://azure.microsoft.com/en-in/pricing/purchase-options/azure-account) requires a card for verification. |
| [Cartesia](https://www.cartesia.ai/pricing) | 20,000 credits per month shared by recognition and synthesis. | Suitable for a personal demo. Commercial use requires a paid plan. |

**First call decision.** Use Deepgram with free credits only. Start with [Nova-3](https://developers.deepgram.com/docs/models-languages-overview) for English transcription and [Aura-2 Thalia](https://developers.deepgram.com/docs/tts-models) for speech through [Pipecat](https://github.com/pipecat-ai/pipecat/blob/main/examples/voice/voice-deepgram.py). Agno controls the conversation. Keep the key on the server. If the balance runs out, stop Deepgram and use the local speech pair.

At published rates, 10 minutes of monolingual streaming and 4,000 reply characters use about $0.17 of credit ($0.048 + $0.12). This excludes model generation. Before choosing a long-term pair, compare the same spoken questions on both cloud and local speech, including “Zerodha”, “Kite” and “demat”. Record transcription mistakes, pronunciation, first audio delay and interruption behavior. These results are unmeasured.

## Language model for the demo

**Keep the current OpenAI generation model.** Use the [generation settings](../backend/config/llm.yaml) through the [Agno adapter](../backend/src/voicerag/generation/llm.py). Keep embeddings local. OpenAI requests can draw on the prepaid balance. Check available credit before testing.

Test streaming tool calls in text first. A search turn typically uses two model requests. The first chooses the search tool and the second uses the passages to reply. Track model requests separately from speech usage.

## Proposed build order

These are time limits for the first attempt. The schedule assumes working credentials, free Deepgram credit, compatible packages and an accessible local index. A failed setup check puts the midnight target at risk.

| Elapsed time | Work | Pass condition |
| --- | --- | --- |
| 0–5 min | Check available credits, Qdrant, the local embedder, microphone and Python dependencies. Start resolving Pipecat’s WebRTC and Deepgram packages. | The selected services and local index are available. |
| 5–18 min | Use [Pipecat’s local browser client](https://docs.pipecat.ai/pipecat/deployment/running-bots-locally) and SmallWebRTC with a fixed reply. | A spoken phrase produces a transcript and audible response. |
| 18–33 min | Bind the search tool and runtime context to Agno. Exercise the conversation from the text CLI. | A greeting skips search, a company question searches and a repeat reuses evidence. |
| 33–45 min | Connect final transcripts to the same loop, stream speakable replies and cancel interrupted turns. | A new utterance cuts off playback. Old audio never resumes. |
| 45–50 min | Run the browser conversation below and record search decisions and time to first audio. | All five behaviors pass in one call. |

## Deadline acceptance

Use one browser session on localhost. Choose a company question with a known passage in the existing index. Keep this call short to limit OpenAI usage.

- [ ] Greet the agent and hear a direct greeting with zero searches.
- [ ] Ask the company question and hear an answer supported by a logged source passage.
- [ ] Request a repeat and confirm the search count stays the same.
- [ ] Ask for a detail missing from the available documents. Hear a clarification or an honest refusal.
- [ ] Interrupt a spoken reply with a new request. Hear the new response without stale audio.

## After the first call

Complete the [Phase 4 checks](<../Voice RAG Agent — Development Plan.md#phase-4-voice>) with 10 spoken questions and at least 20 turns. Report median and 95th percentile times from end of speech through transcript, optional search, first model text and first audio. Mark skipped searches separately. Check isolation across calls, compare speech pairs and record the architecture decision. Run formal evaluations only on owner request.
