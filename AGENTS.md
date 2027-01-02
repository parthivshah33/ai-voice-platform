# Project guidance

- Package code lives in `backend/src/voicerag/`, configuration in `backend/config/`, and tests in `backend/tests/`.
- Read `frontend/AGENTS.md` before frontend work. The dashboard is an API client.
- Keep pipeline stages usable from the CLI without a frontend or API process.
- Use Pydantic v2 for structured records and YAML loaders.
- Preserve crawl output, chunks, embedding caches, Qdrant data and golden labels unless the owner approves changes.
- Keep secrets in `.env` and never commit them.
- Run formal evaluations only when the owner requests them.
- Project plans, decisions and phase notes are in the sibling folder `Company Representative Voice Agent - extra/project-documentation`.
