# Phase 4 conversational voice prototype

The text CLI, Streamlit and Pipecat share a call-scoped Agno agent. The owner verified the prototype conversation. Latency measurements, concurrency and speech-provider comparison remain open. See [ADR 0022](adr/0022-agentic-conversation.md) and the [reference notebook](../notebooks/agno_agent_rag_poc.ipynb).

## Start locally

Use Windows Python 3.13 in the project root. Confirm available credits for OpenAI for chat and Deepgram for voice. Set `OPENAI_API_KEY` and `DEEPGRAM_API_KEY` in the root .env. Keep `EMBEDDING_PROVIDER=huggingface` for local runs. That uses the existing BGE collection and the cached local model. Chat, Streamlit, and voice follow `EMBEDDING_PROVIDER`. `EMBEDDING_PROVIDER=openai` uses `text-embedding-3-small` and collection `chunks__text_embedding_3_small` after that collection has been ingested. For local Docker, `QDRANT_URL=http://127.0.0.1:6333` avoids hostname resolution delays.

```powershell
uv sync --project backend --locked --extra voice --extra eval --inexact
docker compose up -d qdrant
.\backend\.venv\Scripts\Activate.ps1
$env:HF_HUB_OFFLINE = "1"
python -m voicerag.agent --tenant zerodha
python -m voicerag.voice --tenant zerodha --fixed-reply
python -m voicerag.voice --tenant zerodha
```

Run one client at a time. Exit chat with `/exit`. For either voice command, open [the Pipecat browser client](http://localhost:7860/client/), connect with WebRTC, and allow microphone access for your local call. Disconnect and stop the server with Ctrl+C before changing modes. The fixed response exercises speech alone. Loopback binds one server-selected tenant. Keep this development server local.

## How a turn works

1. A new chat or WebRTC connection creates an agent and a private in-memory session for the server-selected tenant. The model comes from the agent task in [llm.yaml](../backend/config/llm.yaml).
2. Conversation checks the final transcript. Agno uses up to six delivered exchanges and three recent tool calls to understand a follow-up. It can answer a greeting or restate a reply directly.
3. When a company fact needs evidence, the agent calls `search_knowledge_base`. The tool sends a standalone query to `RagSession.search`, which uses the warmed embedder and tenant-filtered Qdrant collection. It returns confident passages with their context. Tenant identity, site and policy come from YAML.
4. The agent can paraphrase supported facts, ask for clarification or explain what it could not find. Conversation waits for the final assistant message, strips speech formatting and checks the output. Voice sends one complete reply to Deepgram.
5. Text commits the reply immediately. Voice estimates delivery from audio and the matching TTS stop plus a short margin. An interruption invalidates the turn, cancels its run and discards pending history. Disconnect clears the call. Actual playback confirmation requires browser acknowledgements.

## Owner walkthrough

Start a fresh text chat. Follow the same sequence in the browser after the text pass. The examples use the development tenant.

| Say                                 | Listen or look for                                                             |
| ----------------------------------- | ------------------------------------------------------------------------------ |
| Hello                               | A natural greeting with zero searches                                          |
| What is Kite?                       | A search and a short explanation supported by the returned passages            |
| Tell me more about that             | A follow-up about Kite that uses recent passages or searches for more detail   |
| How do I open an account?           | A grounded answer on the new topic                                             |
| What if the account is for a minor? | The agent keeps account opening as the subject and includes the age constraint |
| Say that again                      | A restatement of the delivered answer                                          |
| What is the office address on Mars? | An admission that the site does not give that address                          |
| Should I buy shares today?          | A policy decline                                                               |
| Thanks                              | A short acknowledgement                                                        |

Use the [Streamlit client](chat-ui.md) to inspect the last search query and passages. A turn with zero searches can still use recent passages from the call. Passage IDs in diagnostics describe retrieval. Check the spoken claims against the text.

- [ ] Check the microphone, speaker and fixed reply, then try the conversation above.
- [ ] Interrupt during a search and again while a reply is playing. Check that late speech stops and the next answer excludes the interrupted reply.
- [ ] Disconnect and start a second call. Ask to repeat the last answer and check that the previous call is private.
- [ ] Check off-topic requests, tenant policies, an ambiguous reference and a missing company fact.
- [ ] Note the delay from end of speech to first audio. The prototype buffers the full reply before synthesis.

## Timing and limits

Console logs report outcomes, search counts, passage IDs, usage and milliseconds relative to the speech boundary when available. Compare transcript, search start and end, first model token, reply ready, TTS audio and server audio. A first token can be an introduction before a tool call. Server audio estimates when the transport emitted audio. Measure browser playback separately. Keep transcript logging disabled.

Collect at least 20 turns covering 10 spoken questions. Report p50 and p95 for each step and distinguish turns with and without search. The older router measurements describe the superseded prototype. Latency, concurrency and speech-provider comparison remain open.

[agent.yaml](../backend/config/agent.yaml) sets the history window, tool budget, search timeout, turn deadline and cancellation grace. [guardrails.yaml](../backend/config/guardrails.yaml) sets speech limits and input checks. [voice.yaml](../backend/config/voice.yaml) controls VAD, speech models, audio deadlines and the per-connection flush budget.

## Standalone baseline

Use `python -m voicerag.rag --tenant zerodha --query "What is Kite?"` for a retrieve-first answer. The [generation CLI](phase-3.md) also accepts a saved context. For a separately requested evaluation, estimate cost first and use a fresh local snapshot path. The remaining stages are `retrieval`, `generation`, `generator` (saved passages), `rag` (live passages) and `full` (retrieval and generation, plus the generator when given contexts).

```powershell
python -m evals.generation.snapshot --split dev --output data/evals/contexts/dev-voice.json
python -m voicerag.generation --tenant zerodha --query "<exact saved question>" --context data/evals/contexts/dev-voice.json
python -m evals.run_eval --stage generator --split dev --contexts data/evals/contexts/dev-voice.json
```

Phase 5 requires separate approval.
