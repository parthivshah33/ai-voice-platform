<p align="center">
  <img src="docs/images/banner.png" alt="AI Voice Platform: a company representative that speaks from your website" width="100%" />
</p>

<p align="center">
  <img alt="Python 3.13" src="https://img.shields.io/badge/Python-3.13-1b2430?style=flat-square" />
  <img alt="FastAPI" src="https://img.shields.io/badge/FastAPI-API-1b2430?style=flat-square" />
  <img alt="Next.js" src="https://img.shields.io/badge/Next.js-dashboard%20%2B%20widget-1b2430?style=flat-square" />
  <img alt="Pipecat" src="https://img.shields.io/badge/Pipecat-WebRTC%20voice-1b2430?style=flat-square" />
  <img alt="Qdrant" src="https://img.shields.io/badge/Qdrant-tenant%20search-1b2430?style=flat-square" />
</p>

# AI Voice Platform

A business website already holds the answers. Visitors still leave, or they call support with the same questions. This project turns those pages into a spoken representative: the owner trains an agent on the site, pastes one script tag, and visitors talk to it in the browser.

The agent answers from that business’s pages. If the site does not cover the question, it says it does not know.

Zerodha is the first demo tenant, built from public website content.

<p align="center">
  <img src="docs/images/dashboard.png" alt="Owner dashboard for training a Zerodha voice agent and copying the website snippet" width="100%" />
</p>

<p align="center">
  <img src="docs/images/widget-open.png" alt="Visitor voice widget open on a sample Zerodha page" width="100%" />
</p>

## How it works

<p align="center">
  <img src="docs/images/product-flow.png" alt="Six steps from signup and training to a visitor call with grounded answers" width="100%" />
</p>

1. A business creates an account and adds up to three page addresses.
2. A worker crawls those pages, splits them into passages, and stores embeddings in Qdrant.
3. The owner tests a call, then copies a snippet onto the company website.
4. A visitor opens the widget and talks. Audio travels over WebRTC. Speech is transcribed, the agent decides whether to search, and the reply is spoken back.

## Architecture

The system has two paths that share the same knowledge.

**Training** runs offline. The owner starts a job, a worker crawls the allowed pages, cleans the text, chunks it, embeds it, and writes the vectors with a tenant id.

**A live call** stays on the request path. The browser talks to the voice service. Deepgram handles speech-to-text and text-to-speech. An agent decides whether the question needs a search. Retrieval always stays inside the current tenant. The model cannot choose another company’s pages.

<p align="center">
  <img src="docs/images/architecture-overview.png" alt="Component overview of the owner dashboard, API, voice service, training worker, and external speech and language APIs" width="100%" />
</p>

| Piece          | Role                                                         |
| -------------- | ------------------------------------------------------------ |
| Next.js app    | Owner dashboard, session cookie, visitor widget              |
| FastAPI        | Accounts, training jobs, text chat, call signalling          |
| Voice pipeline | WebRTC audio, turn detection, interruption, spoken replies   |
| Worker         | Crawl, chunk, embed, and index a tenant’s pages              |
| Qdrant         | Shared vector collection, filtered by tenant on every search |
| SQLite         | Users, sessions, API keys, and training jobs                 |

The detailed diagram below is the current single-server design: Caddy and Next.js on the public HTTPS path, WebRTC audio direct to the Python process, and the worker beside the API.

<details>
<summary>Detailed architecture</summary>

<p align="center">
  <img src="docs/images/architecture-detailed.png" alt="Detailed single-server architecture covering signup, training, WebRTC calls, retrieval, and speech" width="100%" />
</p>

A spoken turn waits until the caller finishes, then transcribes, optionally searches, writes a full reply, checks it, and only then starts speech. That keeps the spoken answer aligned with the guardrails. It also adds wait time, which is the first latency change on the roadmap.

<p align="center">
  <img src="docs/images/voice-turn-latency.png" alt="Local measurement of one searched voice turn, with first audio around 2.7 seconds median on a small sample" width="100%" />
</p>

The latency chart is a small local sample. Search itself is a thin slice. The two model calls and waiting for the full reply dominate the turn.

</details>

## What is already built

- Multi-tenant signup, training, and a copy-paste website widget
- Grounded answers with tenant isolation in retrieval
- Real-time voice with interruption: if the caller starts talking, the unfinished reply is dropped
- Text chat and a command line for each pipeline stage
- A golden question set and evaluation scripts for the retrieval path

This is a working prototype on one machine. Concurrent calls are capped at one while that path is still being tested. The public server is not live yet.

## Run locally

You need Python 3.13, [uv](https://docs.astral.sh/uv/), Node.js 20+, and Docker. An NVIDIA GPU is optional; embeddings fall back to CPU.

Copy `.env.example` to `.env` and set `OPENAI_API_KEY`, `DEEPGRAM_API_KEY`, and `ADMIN_API_KEY`. Leave `EMBEDDING_PROVIDER=huggingface` unless you are switching embedding models.

```bash
uv sync --project backend --locked --extra api --extra voice --inexact
source backend/.venv/bin/activate   # Windows: .\backend\.venv\Scripts\Activate.ps1
python -m playwright install chromium
docker compose up -d
```

Start these in separate terminals:

```bash
python -m voicerag.api
python -m voicerag.worker
```

```bash
cd frontend
npm install
npm run dev
```

Open [http://localhost:3000](http://localhost:3000). The API is at [http://127.0.0.1:8000](http://127.0.0.1:8000), with docs at [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs).

Then:

1. Create an account and enter a small public website.
2. Keep one or two addresses, choose **5 (quick test)**, and train.
3. When training finishes, choose **Talk** and ask about that site.
4. Copy the snippet, or open the sample page.

To sign in to a tenant that is already trained:

```bash
python -m voicerag.api.accounts create --tenant zerodha --email you@example.com
```

The sample page is `http://localhost:3000/demo?tenant=<tenant_id>`.

## Command line

Every pipeline stage still runs without the dashboard. Qdrant must be up.

```bash
python -m voicerag.ingestion --tenant zerodha
python -m voicerag.retrieval --tenant zerodha --query "delivery brokerage"
python -m voicerag.generation --tenant zerodha --query "delivery brokerage"
python -m voicerag.agent --tenant zerodha
```

Use `--from-crawl` to ingest an existing crawl. For a local text chat:

```bash
python -m streamlit run backend/scripts/chat_ui.py
```

That needs the `ui` extra.

## Tests

```bash
python -m unittest discover -s backend/tests -t backend
python -m unittest discover -s evals/tests -t .
cd frontend && npm run lint && npm run build
```

Formal evaluations use paid model calls. Run them only when you choose to.

## Deploy

The first public shape is one Ubuntu server:

```bash
docker compose -f compose.prod.yaml up -d --build
```

Set `DOMAIN`, `SIGNUP_CODE`, `APP_ENV=production`, `OPENAI_API_KEY`, and `DEEPGRAM_API_KEY`. Open TCP 80 and 443, and UDP 32768–60999. Caddy terminates HTTPS. The stack has been rehearsed locally. A public host is the next deploy step.

## Scaling from here

Today the live path is a modular monolith on one server: one API process, one worker, SQLite, and in-memory call state. That is the right size for a prototype. It is also the first ceiling.

The next steps, in order:

1. **Speak sooner.** Stream the reply sentence by sentence, and keep a guard on each sentence.
2. **Measure one worker.** Load-test concurrent calls before raising the current one-call cap.
3. **Move state out of the process.** Put sessions, rate limits, and call ownership in Redis, and accounts and jobs in Postgres.
4. **Split the planes.** Keep HTTP on stateless API replicas, and run voice calls on workers that can drain during deploys.
5. **Harden media and tenancy.** Add TURN for networks that block UDP, then a media service if calls need to spread across machines. Give each tenant a concurrency and budget quota so one busy site cannot starve the others.
6. **Grow the index and the ops surface.** Replicate Qdrant as the corpus grows, and add traces, stage timings, and cost per tenant.

Start with capacity numbers, then split services.

## Repository

| Path                    | Contents                                                 |
| ----------------------- | -------------------------------------------------------- |
| `backend/src/voicerag/` | Ingestion, retrieval, generation, voice, API, and worker |
| `backend/config/`       | Component settings and one YAML file per tenant          |
| `frontend/`             | Dashboard and visitor widget                             |
| `evals/`                | Golden questions and evaluation scripts                  |
| `docs/images/`          | Architecture diagrams and product screenshots            |
| `compose.yaml`          | Local Qdrant                                             |
| `compose.prod.yaml`     | Single-server stack                                      |

Secrets stay in `.env`. Do not commit that file.
