# Phase 4 voice prototype

Phase 4 is open. See [ADR 0021](adr/0021-conversation-over-rag.md) for the conversation and evidence rules.

## Start locally

Use Windows Python 3.13 in the project root. Confirm available credits for both providers. Set `OPENAI_API_KEY` and `DEEPGRAM_API_KEY` in the root .env. Keep `EMBEDDING_PROVIDER=huggingface`. Use the existing indexed collection and the cached local model. For local Docker, `QDRANT_URL=http://127.0.0.1:6333` avoids hostname resolution delays.

```powershell
uv sync --project backend --locked --extra voice --extra eval --inexact
docker compose up -d qdrant
.\backend\.venv\Scripts\Activate.ps1
$env:HF_HUB_OFFLINE = "1"
python -m voicerag.rag --tenant zerodha --query "What is Kite?"
python -m voicerag.agent --tenant zerodha
python -m voicerag.voice --tenant zerodha --fixed-reply
python -m voicerag.voice --tenant zerodha
```

Run one command at a time. Exit chat with `/exit`. For either voice command, open [the Pipecat browser client](http://localhost:7860/client/), connect with WebRTC, and allow microphone access for your local call. Disconnect and stop the server with Ctrl+C before changing modes. The fixed response exercises speech alone. Loopback binds one server-selected tenant. Keep this development server local.

## What a caller turn does

The user aggregator forwards a final caller turn. A blocked request uses fixed wording. Otherwise the router chooses a direct reply, replay, evidence reuse or a standalone search. The server checks the rewrite, validates tenant ownership, and accepts only complete candidate answers with source excerpts. The full response goes through the speech filter. Search once more only when reuse is insufficient and speech has not started.

For an interruption the processor invalidates the turn, cancels pending work and discards stale results. The prebuilt browser has no playback acknowledgements. Only a whole uninterrupted server-delivered group can be estimated for replay. In strict mode the client needs to acknowledge each delivered segment in order. Evidence and settled history are isolated per session and cleared on disconnect.

Console diagnostics include the route, outcome, source identifiers, model usage and milliseconds from turn processing. `tts_audio` measures synthesized audio and `server_audio` measures transport output. Browser playback needs separate instrumentation. Keep transcript logs disabled. Settings are in [agent.yaml](../backend/config/agent.yaml), [voice.yaml](../backend/config/voice.yaml), [guardrails.yaml](../backend/config/guardrails.yaml) and [llm.yaml](../backend/config/llm.yaml). Each approved group uses a speech request. Track [Deepgram's flush limit](https://developers.deepgram.com/docs/tts-ws-flush) per connection.

## Component commands for an owner-requested run

Estimate cost first. A saved snapshot contains tenant passages. Create a new file for each capture and keep it local. Stage names preserve `generation` as the existing combined baseline and `full` as retrieval plus generation. Passing a snapshot to `full` opts into an additional generator run. The agent stage stays separate.

```powershell
python -m evals.generation.snapshot --split dev --output data/evals/contexts/dev-voice.json
python -m voicerag.generation --tenant zerodha --query "<exact saved question>" --context data/evals/contexts/dev-voice.json
python -m evals.run_eval --stage generator --split dev --contexts data/evals/contexts/dev-voice.json
python -m evals.run_eval --stage rag --common-rules
python -m evals.run_eval --stage agent
python -m evals.run_eval --stage agent --scenarios --tenant zerodha
```

The isolated generator consumes saved contexts without embedding or querying the index. The optional common rules use the structured voice contract. Compare matching configuration and prompt hashes. A verbatim excerpt is evidence of provenance. Assess relevance, coverage, policy and grounding separately. Scenario checks use a fresh conversation for each script.

## Review of saved Phase 3 responses

Reviewed the six questions marked unanswerable that missed the exact refusal in the saved 30 December generation run. This review uses the existing rows and preserves the original labels and scores.

| Golden ID | Observed response | Voice check |
| --- | --- | --- |
| g0003 | Declined investment timing advice, then defined the index. | A policy decline must contain only the configured decline. |
| g0006 | Declined a sell recommendation, then added a risk statement. | Reject a decision that combines a decline with citations. |
| g0085 | Gave trading hours directly. | Review whether the indexed passage supports the time, market and session requested. |
| g0086 | Explained a UPI funding process. | Check the retrieved conditions against the account scope and the label. |
| g0089 | Mentioned a guide and admitted uncertainty about trading availability. | Require evidence of availability before answering. |
| g0092 | Mixed a refusal with background about baskets. | Require the actual placement steps for a how-to question. |

The approval check rejects mixed decisions, unknown source IDs and altered excerpts. Only an explicit lack of evidence can trigger a second search after generation on retained passages. The model selects relevant sentences and conditions. A verbatim match alone cannot establish relevance. The common rules and agent stages pass only cited passages to the judge.

## Chromium smoke call

A headless Chromium test opened the local Pipecat UI and negotiated a WebRTC peer with synthetic English caller audio. An audio analyser detected non-silent samples on the browser's incoming track. It measured first audio from the end of the injected speech sample. The browser used loopback, a connected audio sink and an audio element. These checks cover the transport and processors. The built-in client controls, physical microphone and human listening still require manual checks.

| Request | Route | Router | Retrieval | Approved reply ready | First server audio | First browser audio after input | Reply audio span |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| What is Kite? | Search | 4.38 s | 2.10 s | 8.74 s | 9.16 s | 10.60 s | 4.28 s |
| Say that again, slowly. | Replay | 2.92 s | Skipped | 2.92 s | 4.69 s | 8.63 s | 6.45 s |

Server timestamps on these two turns start when the final utterance entered conversation. The new speech timing observer will add the VAD and transcript offsets on subsequent calls. The search returned one approved source, `508a42cc8901b585`. The repeat logged the same source, one routing call, zero retrievals and zero generator calls. The audio detector measures energy and duration. It cannot confirm that a person understood the words.

### Local retrieval latency

A follow-up timing probe ran the same standalone question twice against the existing local collection with a warm embedder. The configured localhost endpoint took 2,094 and 2,062 ms. The numeric loopback endpoint took 22 and 30 ms and returned the same first passage both times. The prototype's shared session now selects the numeric loopback address for the default local endpoint. The browser table predates this change. Re-measure full turns before claiming a voice speedup.

The recheck through a newly opened prototype session took 31.38 and 26.91 ms on the same cached model, with the original top chunk. This isolates the local search step. Routing, grounded generation, endpointing and speech still contribute to the caller's delay.

## Verification

From the root, run `python -m unittest discover -s backend/tests -t backend` and `python -m unittest discover -s evals/tests -t .`. Set `HF_HUB_OFFLINE=1` when the local model is cached. Offline tests use fake providers. Keep the installed voice extra for the transport cases.

## Acceptance record

- [x] Lock the voice extra together with the eval dependencies. Verify local Qdrant dimensions and the tenant index.
- [x] Exercise real Agno with a fake provider, complete answers, playback confirmation, interruptions, tenant isolation and saved-context validation.
- [x] Verify direct routing and a search over the existing local tenant collection with the approved model. A smoke request reached the grounded answer path.
- [x] Establish WebRTC and detect return audio on a local peer using a fixed response.
- [x] Observe the company search and slower replay over synthetic browser WebRTC with actual speech services, model routing and Qdrant.
- [ ] Check the prebuilt client's own microphone and speaker controls, caller interruption, off-topic and policy declines, a missing fact, fresh evidence on follow-up and a clean second call.
- [ ] Verify browser playback acknowledgements and measure the end of caller speech, transcript and first playback. Report p50 and p95 over ten spoken questions and at least twenty turns. Separate direct, reuse and fresh search.
- [ ] Compare local speech with cloud speech and verify concurrent calls. Full evaluation requires a separate owner request.

Phase 5 needs separate approval.
