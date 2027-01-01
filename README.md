# Company Representative Voice Agent

A multi-tenant voice agent that answers as a company's representative, using only that company's website. The first tenant is Zerodha.

## Current status

[Phase 5](docs/phase-5.md) adds an HTTP API, a small jobs database and an ingestion worker. Phase 6 has not started.

The [Phase 4 prototype](docs/phase-4.md) shares one Agno agent per chat or WebRTC call. It uses recent conversation history and can search the current tenant’s website for missing facts. The owner verified the prototype conversation. Latency tables, concurrency and speech-provider comparison remain open.

Phase 1 ingestion and Phase 2 retrieval are available from the CLI. Phase 3 generation code is in place; judge answers with the generation CLI. Eval runs stay owner-triggered. See [docs/phase-3.md](docs/phase-3.md).

## Run locally

```powershell
python -m pip install -e backend
docker compose up -d
python -m voicerag.ingestion --tenant zerodha
python -m voicerag.retrieval --tenant zerodha --query "delivery brokerage"
python -m voicerag.generation --tenant zerodha --query "delivery brokerage"
python -m voicerag.agent --tenant zerodha
```

Qdrant listens on `http://localhost:6333`. Copy `.env.example` to `.env` and fill in secrets.

To run the API and worker (needs the `api` extra), see [docs/phase-5.md](docs/phase-5.md):

```powershell
python -m voicerag.api
python -m voicerag.worker
```

For a local text chat with the RAG agent, see [docs/chat-ui.md](docs/chat-ui.md).

For the visitor voice widget, start the voice server and the Next.js app, then open [http://localhost:3000/demo](http://localhost:3000/demo). See [docs/widget.md](docs/widget.md).

## Docs

- Development plan: [Voice RAG Agent — Development Plan.md](Voice%20RAG%20Agent%20%E2%80%94%20Development%20Plan.md)
- Architecture decisions: [docs/adr/](docs/adr/)
- Decision index: [DECISIONS.md](DECISIONS.md)
- Agent notes: [AGENTS.md](AGENTS.md)

Until Phase 6, use the CLI or the local API. The operator dashboard is a later client of the same code. The visitor widget is a separate client-facing surface.
