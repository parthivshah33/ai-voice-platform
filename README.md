# Company Representative Voice Agent

A multi-tenant voice agent that answers as a company's representative, using only that company's website. The first tenant is Zerodha.

## Current status

Phase 1 ingestion is available from the CLI. Phase 2 retrieval and eval code is in place; live eval runs are still owner-triggered. See [docs/phase-2.md](docs/phase-2.md).

## Run locally

```powershell
python -m pip install -e backend
docker compose up -d
python -m voicerag.ingestion --tenant zerodha
python -m voicerag.retrieval --tenant zerodha --query "delivery brokerage"
```

Qdrant listens on `http://localhost:6333`. Copy `.env.example` to `.env` and fill in secrets.

## Docs

- Development plan: [Voice RAG Agent — Development Plan.md](Voice%20RAG%20Agent%20%E2%80%94%20Development%20Plan.md)
- Architecture decisions: [docs/adr/](docs/adr/)
- Decision index: [DECISIONS.md](DECISIONS.md)
- Agent notes: [AGENTS.md](AGENTS.md)

Until Phase 6, use the CLI. The dashboard is a later client of the same code.
