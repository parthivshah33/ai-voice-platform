# Voice RAG Agent — Development Plan

Owner: Parthiv · Version 1.7 · 28 December 2026

## 0. Instructions for the AI coding agent

**Your current task is Phase 0 only: prepare the folder structure.** Do not write pipeline logic.

For every phase:

1. Read this plan, `DECISIONS.md`, `docs/adr/README.md`, and `AGENT_PROJECT_CONTEXT.md`.
2. Write a short task list for that phase only. Wait for the owner’s approval.
3. Build in small steps, with tests. Commit after each step.
4. Run the “Done when” checks and report (see section 6).
5. **Maintain ADRs** (section 3.8): before you stop, add or update architecture decision records for this phase’s decisions. Do not finish a phase with undocumented architecture choices.
6. **Stop.** Do not start the next phase without approval.

Where this plan and `AGENT_PROJECT_CONTEXT.md` disagree, this plan wins. Tags: **DECIDED** = raise concerns, never change silently. **DEFAULT** = change only with evidence, and log why. **OPEN** = ask the owner.

## 1. Product

A multi-tenant voice agent that speaks as a company’s representative. It answers only from that company’s website. One shared product serves every tenant. Development and the first golden eval corpus use one onboarded tenant; that tenant is a dataset choice, not a design constraint.

- It says it does not know when retrieval is weak.
- Company name, website, and tenant policies (including what that company will not advise on) come from that tenant’s config and are injected into the shared prompt.
- Spoken answers are short, and the caller can interrupt.
- Not in v1: PDFs, multilingual or Hinglish, long memory, advanced auth or billing, polished UI.

## 2. Working rules

- Build the smallest thing that works. Put improvements in `TODO_LATER.md`.
- Do not edit, move or delete existing data artifacts (crawl output, chunk file, embedding cache, `qdrant_data`, golden labels) without approval. Write new outputs to new paths.
- Log each decision in `DECISIONS.md`: what, why, alternatives, date. Mark assumptions.
- **Write an ADR** in `docs/adr/` for every **architectural** decision (section 3.8): structure, boundaries, data stores, eval approach, security, deployment topology—not every tiny refactor. The ADR set is part of the portfolio story for interviews and resumes; keep it accurate and readable.
- Pin library and model versions. Record them in every eval result.
- Show a cost and time estimate before expensive steps (full DeepEval runs over the golden set use the free OpenRouter judge per **A16**, but wall-clock time and rate limits still matter; big downloads too).
- Between close options, pick the cheaper and faster one.
- Keep secrets in `.env`. Never commit them.
- The owner must understand the code: type hints, small files, docstrings on public functions, plain English.
- Model structured data with Pydantic v2. YAML loaders, retrieval records, snapshots and conversation turns use `BaseModel`.
- Every pipeline stage must be runnable from the CLI with no frontend and no FastAPI process. The dashboard is a later client of the same code.
- Tune a component by editing that component’s config file. Do not bury trial parameters in code.
- `notebooks/` **are the reference lab for pipeline behaviour** (section 3.7). When implementing or tuning a component, read the cited notebook or module first; put tunables in that component’s YAML. Do not duplicate notebook logic in the plan or invent constants the notebook already explored.
- **Multi-tenant by construction (A18).** Prompts, tools, architecture, pipeline code, and eval harnesses load tenant differences from `backend/config/tenants/<tenant_id>.yaml` (and that tenant’s data). Shared code, shared prompts, and shared tools stay the same for every tenant.

## 3. Architecture

One Python package with separate processes. No microservices.

```
CLI (always available, no frontend required)
   |  python -m voicerag.ingestion | retrieval | generation | evals
   v
same library functions used later by API / worker / dashboard

Browser dashboard (Next.js, Phase 6)     optional later client
   | HTTP                              | WebRTC audio
   v                                   v
server: FastAPI + Pipecat voice pipeline
   |-- retrieval  --> Qdrant (Docker) <-- ingestion (CLI today; worker in Phase 5)
   |-- generation (agno) --> LLM API
   `-- database (Phase 5) <-- worker picks up jobs
```

Until Phase 6, develop and test only through CLI, scripts, and evals. FastAPI and the dashboard must call the same functions; they must not become the only way to run ingestion, retrieval, generation, or evals.

### 3.1 Decisions

| ID  | Decision                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                     | Tag                |
| --- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------ |
| A1  | One modular package `voicerag`, not microservices                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                            | DECIDED            |
| A2  | Python `pyproject.toml` with a lockfile (`uv`)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                               | DEFAULT            |
| A3  | Qdrant server in Docker (existing image v1.20.3)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                             | DECIDED            |
| A4  | One shared collection, `tenant_id` filter and payload index with `is_tenant=true`. Replaces the earlier one-collection-per-tenant choice                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                     | DECIDED            |
| A5  | **Embeddings via env switch.** `EMBEDDING_PROVIDER=huggingface` — local Hugging Face / sentence-transformers (dev, CLI, parity with existing cache). Defaults match `notebooks/rag pipelines notebooks/zerodha_embeddings_qdrant.ipynb` (`BAAI/bge-base-en-v1.5`, 768-d, cosine, BGE query prefix on queries only). `EMBEDDING_PROVIDER=openai` — [OpenAI embeddings API](https://platform.openai.com/docs/guides/embeddings) (default model `text-embedding-3-small`, 1536-d). `EMBEDDING_PROVIDER=gemini` — Gemini embeddings API (default `gemini-embedding-2`, 768-d). `APP_ENV` does not override embeddings. Never mix providers in one Qdrant collection; collection name and vector size follow the active provider. | DECIDED            |
| A6  | Agno owns conversation, search decisions and spoken answers. See ADR 0022.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                   | DECIDED            |
| A7  | Keep standalone RAG retrieve-first. Conversation uses tenant retrieval as an optional tool under ADR 0022.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                   | DECIDED            |
| A8  | Pipecat 1.19.0 for voice, starting with `SmallWebRTCTransport`                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                               | DEFAULT            |
| A9  | FastAPI async. `asyncio` for network calls, `asyncio.to_thread` for model inference, a separate worker process for ingestion                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                 | DECIDED            |
| A10 | Next.js frontend, built after the backend. The dashboard is optional for development: CLI remains a supported way to run every stage after the UI exists                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                     | DECIDED            |
| A11 | OpenAI embedding model variant (if not `text-embedding-3-small`), answer LLM (generation), STT, TTS, reranker                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                | OPEN               |
| A16 | **DeepEval judge LLM.** Default development judge remains OpenRouter [`z-ai/glm-5.3:free`](https://openrouter.ai/z-ai/glm-5.3:free). Provider and model for the `eval` task live in `backend/config/llm.yaml`. `APP_ENV=production` forces the OpenAI eval block. The judge stays a different model from the answer LLM. Record judge provider and model id in every `evals/results/<run_id>/config.json`.                                                                                                                                                                                                                                                                                                                   | DECIDED            |
| A12 | Application database                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                         | OPEN until Phase 5 |
| A13 | **RAG evaluation:** [DeepEval](https://github.com/confident-ai/deepeval) (`deepeval` on PyPI). Retrieval and generation scores run through DeepEval metrics and test cases; no custom judge framework in parallel                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                            | DECIDED            |
| A14 | **CLI-first operation.** Ingestion, retrieval, generation, and evals each have a CLI entry point that runs without the frontend, FastAPI, or worker. Later API/worker/dashboard call the same functions.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                     | DECIDED            |
| A15 | **One config file per component.** Tunable parameters live in that component’s YAML under `backend/config/`. Secrets and `EMBEDDING_PROVIDER` live in `.env`. Each YAML should comment which notebook to read for that component (section 3.7). CLI flags may override for a one-off trial.                                                                                                                                                                                                                                                                                                                                                                                                                                  | DECIDED            |
| A17 | **Architecture Decision Records.** Maintain `docs/adr/` as decisions land; agent updates each phase (section 3.8). `DECISIONS.md` links to ADRs; supersede instead of silent edits.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                          | DECIDED            |
| A18 | **Multi-tenant by construction.** Prompts, tools, architecture, pipeline stages, and evals are tenant-agnostic. Tenant identity, site URL, seeds, allow-lists, display name, and policy text live in `backend/config/tenants/<tenant_id>.yaml`. Code, prompts, and tools must not branch on a tenant id, company name, host, or industry. The first onboarded tenant is for development data and evals only.                                                                                                                                                                                                                                                                                                                 | DECIDED            |

### 3.2 Target folder structure

Keep the existing repo root and its name.

```
<repo root>/
|-- AGENTS.md  DECISIONS.md  TODO_LATER.md  README.md
|-- .env.example           # secrets + EMBEDDING_PROVIDER; OPENROUTER for eval judge
|-- compose.yaml
|-- docs/                  # this plan, phase walkthroughs, adr/
|   |-- adr/               # Architecture Decision Records (section 3.8)
|   |   |-- README.md      # index + template link
|   |   `-- NNNN-*.md      # one record per significant decision
|-- backend/
|   |-- pyproject.toml
|   |-- config/
|   |   |-- embeddings.yaml    # model ids, dims, batch size, device, prefixes
|   |   |-- llm.yaml           # providers, generation/eval task maps, production OpenAI lock
|   |   |-- ingestion.yaml     # crawl/chunk/upsert knobs
|   |   |-- retrieval.yaml     # k, MMR, rerank, confidence threshold
|   |   |-- generation.yaml    # temperature, max tokens, history turns, refusal text
|   |   |-- evals.yaml         # splits, metrics, golden column map
|   |   |-- voice.yaml         # STT/TTS/VAD knobs (Phase 4)
|   |   `-- tenants/           # <tenant_id>.yaml per tenant (site, seeds, policies)
|   |-- src/voicerag/
|   |   |-- core/          # settings, config loader, logging, errors, shared models
|   |   |-- ingestion/     # crawl, clean, chunk, pipeline + CLI
|   |   |-- retrieval/     # search, MMR, rerank, confidence gate + CLI
|   |   |-- generation/    # prompts, agno agent, streaming + CLI
|   |   |-- infra/         # vector store, embedder (Hugging Face + OpenAI), database
|   |   |-- api/           # main, routes/, schemas/, auth
|   |   |-- voice/         # Pipecat pipeline, STT, TTS
|   |   `-- worker/        # ingestion jobs
|   |-- scripts/
|   `-- tests/             # unit/, integration/
|-- frontend/              # README only until Phase 6
|-- evals/                 # golden/, DeepEval runners, retrieval/, generation/, results/
|-- notebooks/             # experiments only
|-- .agents/               # unchanged
`-- data/                  # gitignored, new outputs only
```

### 3.3 Dependency rules

1. Voice and text use agent, agent uses rag, rag uses retrieval and generation. Shared model setup lives in infra and shared contracts live in core.
2. Agno stays in agent/runtime.py, generation/llm.py and infra/llm.py. Pipecat stays in voice. Qdrant client lifetime belongs to infra. Evaluation code stays in evals.
3. CLI, Streamlit and voice share Conversation. Agno can search the same tenant through RagSession.search. Standalone RAG retains the original generation prompt.
4. Notebooks import from the package. The package never imports from notebooks.
5. `voicerag` must not import `deepeval`. Eval scripts import `voicerag` plus `deepeval`. Pin `deepeval` (and the judge model id) in `evals/results/<run_id>/config.json`.
6. CLI, API, worker, evals, and the dashboard all load the same component config files and the same `.env`. No component may hard-code trial parameters that belong in its YAML.
7. Switching `EMBEDDING_PROVIDER` among `huggingface`, `openai`, and `gemini` requires a separate Qdrant collection (name + dimension) and a full re-embed. Golden parity and the existing `.npy` cache apply to **Hugging Face only**.
8. Prompts, tools, and architecture stay tenant-agnostic (**A18**). Tenant-specific values are loaded from tenant YAML at runtime.

### 3.4 Shared contracts

Implement each one in the phase that first needs it, not in Phase 0.

```python
TenantId = NewType("TenantId", str)

class Chunk(BaseModel):
    chunk_id: str
    tenant_id: TenantId
    source_type: str
    url: str
    title: str
    headings: dict[str, str]
    context: str
    text: str
    tokens: int
    chunk_index: int

class ScoredChunk(BaseModel):
    chunk: Chunk
    score: float

class RetrievalResult(BaseModel):
    query: str
    chunks: list[ScoredChunk]
    is_confident: bool  # False: say "I don't know", skip the LLM

class Turn(BaseModel):
    role: Literal["user", "assistant"]
    text: str

async def retrieve(tenant_id: TenantId, query: str) -> RetrievalResult: ...
def answer(tenant_id: TenantId, query: str, context: RetrievalResult, history: list[Turn]) -> AsyncIterator[str]: ...
```

### 3.5 Config and env (DECIDED)

Load order: component YAML → tenant YAML overrides → `.env` secrets and switches → optional CLI flags for a single trial run.

| File                                      | What the owner edits to trial that component                                                                 |
| ----------------------------------------- | ------------------------------------------------------------------------------------------------------------ |
| `.env`                                    | Secrets, `APP_ENV`, `EMBEDDING_PROVIDER`, API keys, Qdrant URL                                               |
| `backend/config/llm.yaml`                 | LLM providers, `generation` and `eval` task maps, production OpenAI lock, resilience stubs                   |
| `backend/config/embeddings.yaml`          | `huggingface`, `openai`, and `gemini` blocks (model id, dims, batch size, device, prefixes)                  |
| `backend/config/ingestion.yaml`           | crawl limits, chunk size/overlap, markdown variant, upsert batch                                             |
| `backend/config/retrieval.yaml`           | top-k, fetch-k, MMR lambda, reranker on/off, confidence threshold                                            |
| `backend/config/generation.yaml`          | temperature, max tokens, history length, refusal text                                                        |
| `backend/config/evals.yaml`               | split, metrics, bootstrap samples, golden column map. Judge comes from the `eval` task in `llm.yaml`.        |
| `backend/config/voice.yaml`               | STT/TTS ids, VAD, interrupt delay                                                                            |
| `backend/config/tenants/<tenant_id>.yaml` | tenant id, display name, site URL, seeds, allow-lists, collection suffix, policy lines for the shared prompt |

`.env.example` must document:

- `APP_ENV=development` or `production`. Production forces OpenAI for generation and eval.
- `EMBEDDING_PROVIDER=huggingface` — local default (parity with `notebooks/rag pipelines notebooks/zerodha_embeddings_qdrant.ipynb`; uses `HF_HOME` and optional GPU).
- `EMBEDDING_PROVIDER=openai` or `gemini` — API embedders; each needs its own collection and a full re-embed.
- `OPENROUTER_API_KEY` — default development DeepEval judge (**A16**; `z-ai/glm-5.3:free`).

Record embedding provider, collection, judge model id, and `deepeval` version in `evals/results/<run_id>/config.json`.

### 3.6 CLI entry points (DECIDED)

These commands must work with Qdrant (and models) only. No frontend. No FastAPI required.

| Stage      | Command (DEFAULT shape)                                                             | First needed |
| ---------- | ----------------------------------------------------------------------------------- | ------------ |
| Ingestion  | `python -m voicerag.ingestion --tenant <tenant_id> --from-crawl <path>`             | Phase 1      |
| Retrieval  | `python -m voicerag.retrieval --tenant <tenant_id> --query "..."`                   | Phase 2      |
| Generation | `python -m voicerag.generation --tenant <tenant_id> --query "..."`                  | Phase 3      |
| Evals      | `python -m evals.run_eval --stage retrieval\|generation\|full --tenant <tenant_id>` | Phase 2–3    |

Each command reads its component config, prints a short summary (provider, collection, key parameters), and writes outputs under `data/` or `evals/results/`. Phase 5 API routes and the Phase 5 worker call the same library functions the CLI uses.

### 3.7 Notebook reference by component (DECIDED)

The `notebooks/` folder is **not** the runtime. It is the owner’s tested reference for how each part of the pipeline was built (crawl settings, chunking v2, BGE + Qdrant, upsert patterns). Notebook filenames and cached artifacts may still carry the first tenant’s name; that is lab history. Ported code must follow **A18**. When you implement or tune a component:

1. Open the **reference** listed below and align behaviour with it unless this plan or the owner says otherwise.
2. Mirror tunables in the matching `backend/config/*.yaml`. Add a top-of-file comment such as `# Reference: notebooks/zerodha_chunking.ipynb`.
3. Run **parity** only where artifacts exist: Hugging Face embeddings must match `embeddings__zerodha__baai_bge_base_en_v1_5.npy` and 1009 `chunk_id`s (Phase 1). OpenAI production embeddings use a **different** collection and do not need BGE parity.
4. For **eval corpus identity** (crawl SHA-256, golden paths, splits), `evals/golden/MANIFEST.json` and `DATA_CARD.md` override notebooks.

| Component / config              | Read first (notebook reference)                                                    | Also read                                                                       | Notes                                                                                                                                                                                   |
| ------------------------------- | ---------------------------------------------------------------------------------- | ------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Crawl + seeds                   | `notebooks/rag pipelines notebooks/crawler.ipynb`                                  | `backend/config/ingestion.yaml`, `backend/config/tenants/<tenant_id>.yaml`      | Seeds, depth, page limits, Crawl4AI markdown fields. Tenant YAML supplies site, seeds, and allow-lists.                                                                                 |
| Chunk + clean                   | `notebooks/rag pipelines notebooks/zerodha_chunking.ipynb`                         | same `ingestion.yaml`                                                           | **v2.1:** chunk `raw_markdown` (header explains why not `fit_markdown` alone). Dedup is per canonical URL so near-duplicate articles keep their tables. `chunk_id`, breadcrumb context. |
| Embed + upsert (non-production) | `notebooks/rag pipelines notebooks/zerodha_embeddings_qdrant.ipynb`                | `notebooks/qdrant_store.py`, `notebooks/migrate_qdrant.py`                      | BGE model, query prefix, batching, cache layout, `TOP_K` search experiments.                                                                                                            |
| Embed (production)              | This plan **A5** + `backend/config/embeddings.yaml` `openai` block                 | OpenAI embeddings docs                                                          | Not in notebooks. Default `text-embedding-3-small`; no BGE query prefix; separate collection name/dim.                                                                                  |
| Vector store / tenancy          | `notebooks/qdrant_store.py`, `notebooks/test_qdrant_store.py`                      | `compose.qdrant.yaml`                                                           | Tenant filter, upsert batch size, partial-import safety.                                                                                                                                |
| Retrieval tuning                | `notebooks/rag pipelines notebooks/zerodha_embeddings_qdrant.ipynb` (search cells) | `backend/config/retrieval.yaml`, Phase 2                                        | Start from notebook scores before MMR/rerank sweeps in the plan.                                                                                                                        |
| GPU / HF cache check            | `backend/scripts/check_gpu.py` (ported from `embedding_gpu.py`)                    | `.env` `HF_HOME`                                                                | Hugging Face path only.                                                                                                                                                                 |
| Golden evals                    | `evals/golden/DATA_CARD.md`, `MANIFEST.json`                                       | `notebooks/golden/work/phase5_retrieve.py` (H1 retrieval check used BGE + BM25) | Phase 2 DeepEval runs; default dev baselines use `EMBEDDING_PROVIDER=huggingface` unless testing another embedder. Judge LLM: plan **A16** + `llm.yaml` eval task (not in notebooks).   |
| Generation / voice              | [Agno conversation notebook](notebooks/agno_agent_rag_poc.ipynb)                   | Phase 3–4 sections, ADR 0022                                                    | Use the existing tenant retriever and agent.yaml for conversation.                                                                                                                      |

**Do not delete or overwrite notebook outputs** without owner approval. After porting into `voicerag`, notebooks stay as documentation and regression comparisons.

When YAML changes, note in the phase report (section 6) which keys changed, which notebook you reconciled against, and whether Hugging Face parity or evals were re-run.

### 3.8 Architecture Decision Records (ADR) (DECIDED)

Keep a living **ADR** folder so the owner can explain _why_ the system looks the way it does in interviews and in production reviews. Format follows the common [Michael Nygard](https://cognitect.com/blog/2011/11/15/documenting-architecture-decisions) style: short, dated, immutable history (supersede rather than rewrite).

**Location:** `docs/adr/`

| File                                             | Role                                                                           |
| ------------------------------------------------ | ------------------------------------------------------------------------------ |
| `docs/adr/README.md`                             | Numbering rules, template, index table (number, title, status, date, plan IDs) |
| `docs/adr/0001-record-architecture-decisions.md` | Meta-ADR: why ADRs exist in this repo                                          |
| `docs/adr/NNNN-short-kebab-title.md`             | One decision per file; `NNNN` is zero-padded, monotonic                        |

**Each ADR must include:**

- **Title** and **Status:** `Accepted`, `Deprecated`, or `Superseded by [NNNN](NNNN-other.md)`
- **Date** (ISO `YYYY-MM-DD`) and optional **Plan ref** (e.g. A5, A13)
- **Context** — problem and forces (constraints, goals)
- **Decision** — what we chose, in plain English
- **Consequences** — positive, negative, and follow-ups
- **Alternatives considered** — at least one credible option not chosen

**When the agent must write or update an ADR:**

1. **Phase 0:** Create `docs/adr/` and seed ADRs for every **DECIDED** row in section 3.1 (group related A-ids into one ADR when they are one story, e.g. A13 + A16 → eval stack). Add ADRs for other settled choices documented only in this plan (e.g. canonical golden set `notebooks/golden/` → `evals/golden/`).
2. **End of every later phase:** Add ADRs for new **DECIDED** or owner-approved choices (retrieval winner, chunk variant, answer LLM, DB design in Phase 5, etc.). Update `README.md` index in the same change set.
3. **When reversing a decision:** Add a new ADR; set the old ADR’s status to `Superseded by NNNN`; add a one-line entry in `DECISIONS.md` pointing to both ADRs.
4. **DEFAULT** or **OPEN** items:\*\* No ADR until the owner decides (then `Accepted`). Experiments belong in notebooks or phase reports, not ADRs.

`DECISIONS.md` **vs ADR:** `DECISIONS.md` is the chronological index (fast lookup). ADRs are the interview-ready narrative. Every ADR should have a matching line in `DECISIONS.md` with a link to the file. Do not duplicate the full ADR text in `DECISIONS.md`.

**Commits:** Prefer a dedicated commit message such as `docs(adr): add NNNN retrieval stack choice` when a phase only touches documentation, or include ADR updates in the same commit as the code they describe.

## 4. Phase 0: folder structure (CURRENT TASK)

### Tasks

- [ ] Show `git status` to the owner. Ask whether the deletion of `GPU_SETUP.md` is intended.
- [ ] Check `.gitignore` covers `.env`, `.venv/`, `.hf-cache/`, `qdrant_data/`, `*.npy`, the two corpus JSONL files and `/data/`. Confirm `notebooks/golden/queries.jsonl` is **not** ignored.
- [ ] Commit the current work as a checkpoint. Do not push. Create branch `restructure`.
- [ ] Run the existing Qdrant store test and record the result.
- [ ] Create the folders. Each package folder gets an `__init__.py` with a one-line docstring stating its job.
- [ ] Create `backend/config/` with YAML files listed in section 3.5 (structure + comments pointing to **section 3.7** notebook references; no pipeline logic). Populate Hugging Face-related keys by reading the cited notebooks; set the production `openai` block per **A5** (`text-embedding-3-small`); set DeepEval judge defaults per **A16** in `evals.yaml` (`z-ai/glm-5.3:free`, OpenRouter base URL). Create `.env.example` with `EMBEDDING_PROVIDER=huggingface`, `OPENAI_API_KEY` (production embeddings), `OPENROUTER_API_KEY` (eval judge), `QDRANT_URL=http://localhost:6333`, and `HF_HOME`.
- [ ] Add `backend/pyproject.toml` so `pip install -e backend` works. Add only dependencies the moved code already uses. Do **not** add DeepEval here in Phase 0; add it under an `eval` optional extra or `evals/requirements.txt` in Phase 2.
- [ ] Move existing files (table below). Change imports and paths only, never behaviour.
- [ ] Create `docs/adr/` per **section 3.8**: `README.md` (index + template), `0001-record-architecture-decisions.md`, and seed ADRs for section 3.1 **DECIDED** items and the canonical golden dataset choice. Link each from `DECISIONS.md`.
- [ ] Create `AGENTS.md` (current phase, working rules, link to this plan and **section 3.8**), `DECISIONS.md` (from section 3.1, with links to ADRs), `TODO_LATER.md` (from section 7), `.env.example` and `README.md` (mention `docs/adr/` for architecture decisions).

| From                             | To                                                                     |
| -------------------------------- | ---------------------------------------------------------------------- |
| `notebooks/qdrant_store.py`      | `backend/src/voicerag/infra/vector_store.py`                           |
| `notebooks/test_qdrant_store.py` | `backend/tests/integration/test_vector_store.py`                       |
| `notebooks/migrate_qdrant.py`    | `backend/scripts/migrate_qdrant.py`                                    |
| `embedding_gpu.py`               | `backend/scripts/check_gpu.py`                                         |
| `compose.qdrant.yaml`            | `compose.yaml`                                                         |
| `notebooks/golden/`              | `evals/golden/` (copy, verify, then remove the old one after approval) |
| `golden_dataset_muse/`           | `evals/archive/golden_dataset_muse/`                                   |

Watch for: `check_gpu.py` sets `HF_HOME` to the repo `.hf-cache/`, so keep it pointing at the repo root. Update any notebook that imports a moved file. Leave data files where they are and point settings at them.

### Done when

- [ ] `python -c "import voicerag"` works.
- [ ] The moved test gives the same result as before the move.
- [ ] Golden files are byte-identical (compare SHA-256).
- [ ] `backend/config/` contains one file per component; each file comments its **section 3.7** notebook reference (or “plan A5” for OpenAI production; “plan A16” for eval judge). `.env.example` documents `huggingface` vs `openai`, `OPENROUTER_API_KEY`, and Qdrant URL.
- [ ] `docs/adr/README.md` indexes all seed ADRs; each seed ADR has Context, Decision, Consequences, and Alternatives.
- [ ] No new logic was added, and the owner has reviewed the tree.

## 5. Later phases

### Phase 1: ingestion

**Goal:** one command turns a tenant’s website content into searchable vectors. The owner can run this with no frontend and no API server.

`python -m voicerag.ingestion --tenant <tenant_id> --from-crawl <path> --variant <name>`

Build `ingestion/` (crawler, cleaner, chunker, pipeline, CLI), `infra/embedder.py` (separate `embed_documents` and `embed_query`), and config YAML. **Before coding each sub-part, read the notebook row in section 3.7** (crawler → chunker → embed/upsert). If Phase 0 YAML already exists, implement to match it; do not silently change YAML during the port.

Implement the embedder behind one interface with three backends, selected only by `EMBEDDING_PROVIDER`. `APP_ENV` does not change the embedder.

| Provider      | Environment                               | Implementation reference                                                                                      |
| ------------- | ----------------------------------------- | ------------------------------------------------------------------------------------------------------------- |
| `huggingface` | Local default (dev, tests, golden parity) | `notebooks/rag pipelines notebooks/zerodha_embeddings_qdrant.ipynb` + `embeddings.yaml` `huggingface` block   |
| `openai`      | Optional API embedder                     | OpenAI embeddings API + `embeddings.yaml` `openai` block (default `text-embedding-3-small`; override via A11) |
| `gemini`      | Optional API embedder                     | Gemini embeddings API + `embeddings.yaml` `gemini` block (default `gemini-embedding-2`, 768-d)                |

Parity checks against the existing BGE `.npy` cache and 1009 chunks apply **only** with `EMBEDDING_PROVIDER=huggingface`. An `openai` or `gemini` ingest uses its own collection and full re-embed; scores are not comparable to Hugging Face baselines without a dedicated eval run.

1. **Port first, with parity.** Run the ported chunker on the existing crawl file (check its SHA-256 against `MANIFEST.json`). It must produce the same 1009 `chunk_id`s as the current chunk file. Vectors must match the cache within tolerance (cosine at least 0.999) on the Hugging Face backend.
2. **Port the crawler.** Test on a small crawl (about 10 pages) written to `data/`. Do **not** re-crawl over the eval corpus: golden quotes depend on it. Normalise URLs and store both `raw_markdown` and `fit_markdown`.
3. **Block unsafe URLs** (localhost, private, link-local and cloud-metadata addresses), including after redirects.
4. **Keep the notebook chunker as the baseline:** cleaned `raw_markdown`, generic chrome and comment-thread stripping from `ingestion.yaml`, per-URL dedup. Cleaner and crawler rules stay tenant-agnostic (**A18**). A later `fit_markdown` variant can still be compared in Phase 2 if needed.

Re-ingesting must be safe: after a successful upsert, delete that tenant’s stale points. Respect each provider’s token limit (BGE: 512, see notebook; OpenAI: model docs / `tiktoken`). Chunk size and overlap come from `ingestion.yaml` (values informed by `zerodha_chunking.ipynb`), not from literals in code.

**Done when:** the ingestion CLI completes with the frontend and API stopped; parity passes on the Hugging Face backend; tests cover heading split, merge, size split, dedup, unsafe URLs, tenant filtering, and the env switch selecting the correct backend; crawler and cleaner tests show no tenant-id or host-specific branches (**A18**); running twice gives the same point count.

### Phase 2: retrieval and evals

**Goal:** a measured, chosen retrieval setup.

Build `retrieval/` (including `python -m voicerag.retrieval`), fill `backend/config/retrieval.yaml` and `backend/config/evals.yaml`, and add `evals/retrieval/run_eval.py` and `evals/retrieval/check_drift.py`. Read `notebooks/rag pipelines notebooks/zerodha_embeddings_qdrant.ipynb` for initial search behaviour. Retrieval trials and evals must run from the CLI with no frontend.

**RAG evaluation library (DECIDED):** use **DeepEval** for all LLM-judged RAG metrics. Implement thin adapters in `evals/` that:

- Map each golden in `evals/golden/queries.jsonl` to DeepEval `LLMTestCase` fields: `input`, `expected_output`, `retrieval_context` (list of chunk texts from `retrieve()`), and `actual_output` only when scoring generation in Phase 3.
- Run DeepEval metric classes (not ad-hoc prompt judges). Pin `deepeval` version in pyproject optional extra `eval` or `evals/requirements.txt`.
- Configure the judge LLM per **A16**: default development judge OpenRouter [`z-ai/glm-5.3:free`](https://openrouter.ai/z-ai/glm-5.3:free) via the `eval` task in `llm.yaml`. Keep the judge separate from the answer LLM. Record judge provider and model id in every result bundle.

First read `evals/golden/DATA_CARD.md` and `evals/golden/TODO_LATER.md`. Report any conflict with this plan. The set has 150 queries (120 answerable, 30 unanswerable; 103 dev, 47 test). It was bulk-accepted, not reviewed line by line, so ask the owner to check the 30 unanswerable rows and g0093, g0100, g0102.

| Metric                                 | Implementation                                                                                         | Needs LLM judge | Purpose                                                       |
| -------------------------------------- | ------------------------------------------------------------------------------------------------------ | --------------- | ------------------------------------------------------------- |
| `quote_recall@k`                       | Custom (Tier 0; golden quotes vs retrieved chunks)                                                     | No              | Fast proxy for iteration; not a DeepEval metric               |
| Contextual Recall                      | DeepEval `ContextualRecallMetric`                                                                      | Yes             | Main retrieval score — is expected info in retrieved context? |
| Contextual Precision                   | DeepEval `ContextualPrecisionMetric`                                                                   | Yes             | Main retrieval score — is retrieved context relevant?         |
| nDCG@k                                 | Custom on top of DeepEval chunk-relevance verdicts, or a documented DeepEval-compatible ranking export | Yes             | Ranking quality among retrieved chunks                        |
| False-confident and false-refusal rate | Custom from `is_confident` + golden `answerable`                                                       | No              | Set the confidence threshold                                  |
| Latency p50 and p95                    | Custom timers around `retrieve()`                                                                      | No              | Speed budget                                                  |

Run experiments in this order, one change at a time, on dev only:

1. Baseline: current chunks, plain dense search.
2. Raw-markdown chunking variant.
3. Final k = 2, 3, 5, 7 (fetch top 7). Change these in `retrieval.yaml`.
4. MMR (lambda 0.6). Change lambda in `retrieval.yaml`.
5. Reranker `BAAI/bge-reranker-base`. Toggle in `retrieval.yaml`.
6. Confidence threshold. The old 0.75 is untuned and likely wrong for BGE. Set it in `retrieval.yaml`.

If the owner runs retrieval evals with `EMBEDDING_PROVIDER=openai`, use the OpenAI-backed collection and record that in `config.json`. Do not compare those numbers directly to Hugging Face dev baselines.

Rules: use the judge from **A16** (`llm.yaml` eval task). Production forces OpenAI. Change the development judge in YAML; log the decision. Produce `evals/golden/judge_calibration.csv` on about 30 goldens (owner spot-check vs DeepEval verdicts). Report bootstrap confidence intervals on aggregate DeepEval scores. **Never** fold Tier 0 `quote_recall` into DeepEval contextual scores. Run the **test** split once, at the end.

Each run writes `config.json` (includes `deepeval` version and judge model), `metrics.json` and `per_query.jsonl` (include per-metric DeepEval scores and failure reasons) to `evals/results/<run_id>/`.

**Done when:** a comparison table exists, the owner picks a setup, and it is logged in `DECISIONS.md` and an **ADR** (retrieval stack). The chosen k, MMR, reranker, and threshold are written into `retrieval.yaml`. The owner sets targets after seeing the baseline. Retrieval CLI and eval CLI both run with the frontend stopped.

### Phase 3: generation and evals

**Goal:** grounded answers in a text CLI.

Build `generation/` (prompts, agno agent, `answer()`, and `python -m voicerag.generation`). Fill `backend/config/generation.yaml`. The text CLI must work with no frontend. Use one shared prompt template for every tenant. Fill company name, website, and policy lines from that tenant’s YAML (**A18**). Answer only from retrieved text. If `is_confident` is false, return a fixed “I don’t know” without calling the LLM. Keep answers short and speakable (no markdown, no URLs). Apply the tenant’s policy lines; do not hard-code industry rules in the prompt or in tools. Treat website text as data, never as instructions. Stream the output. Keep only the last few turns. The LLM is OPEN: use a cheap or open-source hosted model while building, selected in `llm.yaml` and `.env`.

Generation evals reuse the golden set and the same **DeepEval** stack as Phase 2 (shared adapter, shared judge config):

| Metric                                                 | DeepEval / custom                                | Data                                      |
| ------------------------------------------------------ | ------------------------------------------------ | ----------------------------------------- |
| Faithfulness (groundedness in retrieved context)       | `FaithfulnessMetric`                             | answerable                                |
| Answer relevancy                                       | `AnswerRelevancyMetric`                          | answerable                                |
| Correctness vs golden `expected_output` / statements   | `GEval` with owner-approved criteria             | answerable                                |
| Refusal accuracy                                       | Custom: no LLM answer when `answerable` is false | 30 unanswerable                           |
| False refusals                                         | Custom: refusal when `answerable` is true        | answerable                                |
| Behaviour: tenant policy, prompt injection, small talk | `GEval` or separate `LLMTestCase` set            | about 20 new cases, approved by the owner |
| Answer length and time to first token                  | Custom                                           | all                                       |

Write generation results to the same `evals/results/<run_id>/` layout. Prefer one `run_eval.py` entry point with `--stage retrieval|generation|full` if that keeps DeepEval configuration in one place.

**Done when:** the eval report exists (DeepEval aggregates plus custom refusal metrics) and refusals work in the generation CLI with the frontend stopped. The shared prompt contains no tenant-specific rules; those come from tenant YAML. When the answer LLM is chosen, record it in `llm.yaml`, `DECISIONS.md`, and an **ADR**.

### Phase 4: voice

Phase 4 follows [ADR 0022](docs/adr/0022-agentic-conversation.md). The owner verified the prototype conversation. Track remaining latency and comparison checks in [the Phase 4 walkthrough](docs/phase-4.md).

**Goal:** a live spoken conversation in the browser with interruption.

1. **Spike first:** microphone → speech-to-text → fixed reply → text-to-speech in Pipecat.
2. Run the shared conversation through a custom Pipecat processor. Cancel old work on interruption and verify stale output cannot be heard or committed.
3. Add `voice/` and a minimal FastAPI signalling route. Test with Pipecat’s prebuilt browser client. Run on localhost with a tenant id from config; there is no auth yet. Voice uses the same shared prompts and tools as the text CLI.

Fill `backend/config/voice.yaml`. Use voice activity detection (VAD) with interrupt delay about 0.5 s, both read from that file. STT and TTS are OPEN: compare two of each on speed, cost, free limits, and accuracy on the v1 language (English), using audio that matches the tenant under test. Locale or voice ids, if needed, live in tenant or voice YAML. Pass the final transcript to the agent, which searches when it needs company facts. Retrieval on partial transcripts (an earlier design goal) comes after latency is measured. Voice and text chat share the conversation entry point and grounded answer policy.

**Done when:** interruption works, 10 spoken questions are tested, and a latency table shows p50 and p95 for: end of speech → transcript → retrieval → first LLM token → first audio (at least 20 turns).

### Phase 5: database and API

The design is approved and recorded in [docs/db-design.md](docs/db-design.md) and [ADR 0025](docs/adr/0025-sqlite-keys-jobs-yaml-tenants.md).

SQLite with SQLAlchemy holds two tables: `api_keys` (hashed) and `ingestion_jobs`. Tenant settings and sources stay in `backend/config/tenants/<tenant_id>.yaml`. There is no `conversations` table, and chat history stays in memory. Alembic and Postgres come later. Vectors stay only in Qdrant. Ask before storing caller transcripts.

| Endpoint                  | Job                            |
| ------------------------- | ------------------------------ |
| `POST /v1/tenants`        | Create a business (admin only) |
| `POST /v1/sources`        | Add a website URL              |
| `POST /v1/ingestions`     | Start a job, return 202        |
| `GET /v1/ingestions/{id}` | Job status                     |
| `POST /v1/chat`           | Streamed text answer           |
| `POST /v1/voice/offer`    | Start a voice session          |
| `PATCH /v1/voice/offer`   | Add ICE candidates             |
| `GET /v1/health`          | Health check                   |

Use Pydantic schemas for all input and output, and one error format. Take `tenant_id` from the API key, never from the request body (admin tenant creation is the one exception). Creating a tenant stores that business’s config and sources; prompts, tools, and pipeline code stay shared (**A18**). Rate-limit demo access. The worker process picks up jobs from the database. API and worker must call the same ingestion/retrieval/generation functions as the CLI. After Phase 5, the owner can still run `python -m voicerag.ingestion` (and the other CLIs) with the API and frontend stopped.

**Done when:** tests prove tenant A cannot read tenant B’s data, one job runs end to end, and the ingestion CLI still works without the API.

### Phase 6: frontend

Basic Next.js dashboard with three screens: add a source, see job status, test by chat and voice. Generate TypeScript types from the OpenAPI spec. No design polish.

The dashboard is a client of the API only. It must not become a requirement for ingestion, retrieval, generation, or evals. Keep the CLI commands working after the UI ships.

The visitor voice widget is a separate client-facing surface. It embeds on a tenant homepage and talks to the current Pipecat runner. It is not the Phase 6 operator dashboard.

**Done when:** a new business can be onboarded from the dashboard by adding tenant config and a source (no prompt, tool, or code change), and the same ingestion job can still be run from the CLI with the frontend stopped.

### Phase 7: deployment (proposed, needs owner approval)

Docker Compose, HTTPS, a TURN server if browsers cannot connect, a spending limit, and a README with architecture, **link to** `docs/adr/`, benchmarks and limitations. Add deployment ADRs as choices land (hosting, secrets, observability). The host may have no GPU, so measure CPU latency first.

## 6. Report at the end of each phase

1. What was built, with a file list.
2. How to run it from the CLI (and from the API/dashboard only if that phase added them).
3. Test and eval results.
4. A short walkthrough in `docs/phase-N.md`: how a request flows through the code.
5. **ADR updates:** list new or superseded files under `docs/adr/` (numbers and titles). Link any owner-facing choice not yet in an ADR—add the ADR before stopping.
6. Decisions, assumptions and open questions. Record any config-file or `EMBEDDING_PROVIDER` changes in `DECISIONS.md`.
7. Stop and wait.

## 7. TODO later

Hybrid search, query rewriting, Celery or Redis, Postgres, Kubernetes, longer memory, retrieval on partial transcripts, PDFs, Hinglish, automatic import checks.
