# Company Representative Voice Agent — project context

**Last updated:** 2026-12-25  
**Workspace:** `D:\Preparation\Company Representative Voice Agent`  
**Purpose of this file:** Paste or attach this document when onboarding an AI agent (Cursor, Claude, etc.) so it has accurate repo layout, current progress, and known constraints.

---

## 1. Executive summary

This repository is an **early-stage RAG data-and-indexing foundation** for a **multi-tenant “company representative” voice agent**. The **pilot tenant is Zerodha** (Indian broker: support, marketing site, Varsity education content).

**What exists today**

- Web crawl → chunking → **BGE-base-en-v1.5** embeddings → **Qdrant** vector store (scripts + notebooks).
- A **chunk-independent golden evaluation dataset v1.0.0** (150 queries) for retriever quality, finalized on disk but **eval runners are not implemented yet**.
- GPU smoke test for embeddings (`embedding_gpu.py`), Docker Compose for Qdrant, unit tests for tenant-isolated Qdrant upserts.
- Local **Matt Pocock–style agent skills** under `.agents/skills/` (workflow helpers; not runtime code).

**What does not exist yet**

- No voice stack (STT/TTS/telephony/WebRTC), no orchestration service, no LLM answer generation layer, no production API.
- No `eval/run_eval.py`, `eval/check_drift.py`, or `judge_calibration.csv` (explicitly deferred).
- Crawl/chunk JSONL artifacts are **gitignored** locally; they may be present on disk but are not necessarily committed.

**Current phase:** Data plane + benchmark labels **done for v1**; **human line-by-line review skipped** (bulk-accepted by owner); **retrieval baselines and voice product** are next.

---

## 2. Target architecture (intent)

```mermaid
flowchart LR
  subgraph ingress["Voice ingress (not built)"]
    STT[STT]
    TTS[TTS]
  end
  subgraph agent["Agent runtime (not built)"]
    Orch[Orchestrator]
    LLM[LLM + tools]
  end
  subgraph rag["RAG (in progress)"]
    Qdrant[(Qdrant)]
    Chunks[Chunk store]
    Emb[Embedding model]
  end
  subgraph content["Content (Zerodha pilot)"]
    Crawl[Crawl4AI crawl]
  end
  Crawl --> Chunks --> Emb --> Qdrant
  Orch --> Qdrant
  Orch --> LLM
  STT --> Orch --> TTS
```

Design choices already reflected in code/docs:

- **Multi-tenant:** single Qdrant collection, `tenant_id` payload filter (`notebooks/qdrant_store.py`).
- **Embeddings:** `BAAI/bge-base-en-v1.5`, 768-dim, cosine distance; collection name `chunks__baai_bge_base_en_v1_5`.
- **Golden labels are chunk-independent:** provenance is page URL + verbatim quotes in `raw_markdown`, not chunk IDs (`notebooks/golden/DATA_CARD.md`).

---

## 3. Status dashboard

| Area                   | Status            | Notes                                                                                                 |
| ---------------------- | ----------------- | ----------------------------------------------------------------------------------------------------- |
| Zerodha crawl          | Done              | 226 pages; SHA-256 `f69ba82e59f96482ced0acde934a7fe4e4f1439cc1fd16edbf1d1408d05b0ccd`; 2026-12-18     |
| Chunking               | Done (notebook)   | 1462 chunks; known gap: `fit_markdown` drops numbered steps vs `raw_markdown`                         |
| Embeddings + Qdrant    | Done (local)      | `.npy` + `.ids.json`; migrate via `migrate_qdrant.py`; embedded SQLite under `notebooks/qdrant_data/` |
| Golden dataset v1.0.0  | Finalized on disk | `notebooks/golden/queries.jsonl`, 150 rows; bulk-accepted, `human_reviewed: false`                    |
| Retrieval / DeepEval   | **Deferred**      | See `notebooks/golden/TODO_LATER.md`                                                                  |
| Voice agent app        | **Not started**   | Initial commit message: “AI voice platform”; only data prep committed                                 |
| `golden_dataset_muse/` | Side artifact     | Muse review funnel notes + `review.csv`; see §6                                                       |
| Git                    | Dirty `main`      | Many untracked dirs; `GPU_SETUP.md` deleted locally                                                   |

---

## 4. Pilot tenant: Zerodha corpus

| Metric                       |                                  Value |
| ---------------------------- | -------------------------------------: |
| Pages crawled                | 226 (support 127, varsity 60, main 39) |
| Usable pages (after filters) |                                    104 |
| Chunks                       |                                   1462 |
| Passages (heading-delimited) |                                    447 |
| Embedding dim                |                                    768 |

**Logged corpus issues (do not silently “fix” without owner decision):**

1. Chunks follow **`fit_markdown`**, while goldens ground answers in **`raw_markdown`** → recall may look worse until chunking is fixed.
2. Duplicate/near-duplicate URLs (http/https, query strings, charge pages).
3. Varsity pages include large **comment threads** in markdown.
4. Crawl skew toward **NRI/HUF/corporate account opening**; fewer funds/withdrawal article bodies.
5. `golden/seeds.txt` has **no real customer questions** yet (R2 overlap caps use defaults).

**Gitignored data files** (expected on developer machine, not in git):

- `notebooks/zerodha_crawled_pages.jsonl`
- `notebooks/zerodha_chunks.jsonl`

---

## 5. Golden dataset (canonical: `notebooks/golden/`)

**Version:** `v1.0.0` (`MANIFEST.json`)  
**Tenant:** `zerodha`  
**Seed:** `42`

| Slice          |    Count |
| -------------- | -------: |
| Total goldens  |      150 |
| Answerable     |      120 |
| Unanswerable   |       30 |
| dev / test     | 103 / 47 |
| time_sensitive |       48 |

**Review status:** Owner bulk-accepted all 150 rows. `review.csv` has `verdict=accept`, but `provenance.human_reviewed` is **`false`** and `review_mode` is **`bulk_accepted_by_owner`**. This is weaker than line-by-line human review.

**Authoritative outputs**

| File              | Role                                                      |
| ----------------- | --------------------------------------------------------- |
| `queries.jsonl`   | Release golden records                                    |
| `review.csv`      | Human review gate (bulk-accepted)                         |
| `MANIFEST.json`   | Version, counts, crawl fingerprint                        |
| `DATA_CARD.md`    | Dataset specification                                     |
| `FINAL_REPORT.md` | Acceptance checklist + known limits                       |
| `PLAN.md`         | Phases 0–6 narrative                                      |
| `TODO_LATER.md`   | Deferred eval work                                        |
| `seeds.txt`       | Placeholder for real customer questions                   |
| `work/*`          | Pipeline scripts, intermediate JSONL/JSON (regeneratable) |

**Deferred (owner: “ignore eval steps as of now”)**

- `eval/run_eval.py` — Tier 0 quote recall, Tier 1 DeepEval Contextual Recall/Precision
- `eval/check_drift.py` — quote validity vs re-crawl
- `golden/judge_calibration.csv`

**Phases:** Recon → pool/sample → generate → auto checks → critic → retrieve (H1/H2) → finalize. Stopped **before** formal eval; Phase 7 not run.

---

## 6. `golden_dataset_muse/` (parallel review notes)

Separate folder with **Muse-generated review funnel documentation** (2026-12-25) and `review.csv`.

Differences called out in `REVIEW_NOTES.md`:

- Built **without** chunks/embeddings in that session (BM25 over page windows only; `cluster_id` null).
- Different style mix (e.g. fewer `short_keyword` rows).
- Same high-level goal: **150 review rows** for human `accept | edit | reject`.

**Agent guidance:** Treat **`notebooks/golden/`** as the **canonical v1.0.0 release** unless the owner explicitly switches to the Muse track. Use `golden_dataset_muse/REVIEW_NOTES.md` for alternate funnel context and data-quality warnings.

---

## 7. Runtime & tooling

### Python

- `requirements.txt` currently lists: **`crawl4ai`** only (notebooks/env likely added more packages in `.venv`).
- `.venv/` — local environment (large `site-packages`; gitignored).
- `embedding_gpu.py` — CUDA check + `sentence-transformers/all-MiniLM-L6-v2` smoke test; sets `HF_HOME` to repo `.hf-cache/`.

### Qdrant

- `compose.qdrant.yaml` — `qdrant/qdrant:v1.20.3`, ports `127.0.0.1:6333` / `6334`, volume `voice-agent-qdrant-data`.
- `notebooks/qdrant_store.py` — tenant-scoped upsert into shared collection.
- `notebooks/migrate_qdrant.py` — upload Zerodha cache to `http://localhost:6333`.
- `notebooks/test_qdrant_store.py` — unittest with ephemeral Qdrant.

### Notebooks (interactive pipeline)

| Notebook                                    | Typical role                             |
| ------------------------------------------- | ---------------------------------------- |
| `notebooks/crawler.ipynb`                   | Crawl4AI → `zerodha_crawled_pages.jsonl` |
| `notebooks/zerodha_chunking.ipynb`          | Chunking → `zerodha_chunks.jsonl`        |
| `notebooks/zerodha_embeddings_qdrant.ipynb` | Embeddings + Qdrant experiments          |
| `notebooks/test.ipynb`                      | Ad-hoc tests                             |
| `.local-notebooks/`                         | Gitignored copies with outputs           |

---

## 8. Agent skills (`.agents/skills/`)

Pinned copies of **mattpocock/skills** (see `skills-lock.json`). Each skill is usually `SKILL.md` + `agents/openai.yaml`.

**Categories (39 skills):** engineering workflow (`code-review`, `tdd`, `implement`, …), specs/tickets (`to-spec`, `to-tickets`), docs (`perfect-docs`), triage/grill/handoff, etc.

These are **IDE/agent workflow aids**, not imported by the voice product.

---

## 9. Git state (snapshot 2026-12-25)

- **Branch:** `main` (tracks `origin/main`)
- **Last commit:** `492b4b3` — “Initial commit for AI voice platform”
- **Local changes:** deleted `GPU_SETUP.md`; modified chunking/embedding notebooks; untracked: `.agents/`, `compose.qdrant.yaml`, `golden_dataset_muse/`, `notebooks/golden/`, Qdrant modules, embedding caches, `skills-lock.json`

---

## 10. Recommended next steps (priority order)

1. **Owner spot-check:** 30 unanswerable goldens + three restored `multi_fact` answers (`DATA_CARD.md` ids g0093, g0100, g0102).
2. **Chunking fix or documented workaround** for numbered procedure steps (`fit_markdown` vs `raw_markdown`).
3. **Implement deferred eval** (`TODO_LATER.md`) before trusting retrieval metrics.
4. **Collect real voice/support questions** into `notebooks/golden/seeds.txt`.
5. **Scaffold voice agent service** (STT → retrieve → LLM → TTS) consuming `qdrant_store` patterns.
6. **Commit/push** current untracked work when ready (large binary embeddings may stay gitignored).

---

## 11. Secrets & safety

- Do not commit `.env`, keys, or PEM files (see `.gitignore`).
- Qdrant bound to localhost in Compose.
- When editing goldens, preserve **verbatim quote rules** (E8) against `raw_markdown`.

---

## 12. Project directory tree

**Omitted from tree (present on disk):**

- `.venv/` — Python virtualenv (~tens of thousands of files under `Lib/site-packages`)
- `.git/` — git metadata
- `.hf-cache/` — Hugging Face model cache (hub blobs; gitignored)
- `.local-notebooks/` — gitignored notebook copies
- Gitignored JSONL: `notebooks/zerodha_crawled_pages.jsonl`, `notebooks/zerodha_chunks.jsonl` (if present locally)

```
Company Representative Voice Agent/
├── AGENT_PROJECT_CONTEXT.md          ← this file
├── .gitignore
├── compose.qdrant.yaml
├── embedding_gpu.py
├── requirements.txt
├── skills-lock.json
│
├── .agents/
│   └── skills/
│       ├── ask-matt/
│       ├── claude-handoff/
│       ├── code-review/
│       ├── codebase-design/
│       ├── diagnosing-bugs/
│       ├── domain-modeling/
│       ├── ea/
│       ├── git-guardrails-claude-code/
│       ├── grill-me/
│       ├── grill-with-docs/
│       ├── grilling/
│       ├── handoff/
│       ├── implement/
│       ├── implement-spec/
│       ├── improve-codebase-architecture/
│       ├── loop-me/
│       ├── migrate-to-shoehorn/
│       ├── perfect-docs/
│       ├── pr/
│       ├── prototype/
│       ├── research/
│       ├── retro/
│       ├── scaffold-exercises/
│       ├── setup-matt-pocock-skills/
│       ├── setup-ts-deep-modules/
│       ├── software-factory/
│       ├── tdd/
│       ├── teach/
│       ├── to-questionnaire/
│       ├── to-spec/
│       ├── to-tickets/
│       ├── triage/
│       ├── wait-what/
│       ├── wayfinder/
│       ├── wizard/
│       ├── writing-beats/
│       ├── writing-for-agents/
│       ├── writing-fragments/
│       └── writing-shape/
│       └── (each skill: SKILL.md, agents/openai.yaml; some + scripts or extra .md)
│
├── golden_dataset_muse/
│   ├── REVIEW_NOTES.md
│   └── review.csv
│
└── notebooks/
    ├── crawler.ipynb
    ├── test.ipynb
    ├── zerodha_chunking.ipynb
    ├── zerodha_embeddings_qdrant.ipynb
    ├── migrate_qdrant.py
    ├── qdrant_store.py
    ├── test_qdrant_store.py
    ├── embeddings__zerodha__baai_bge_base_en_v1_5.npy      (local; often untracked)
    ├── embeddings__zerodha__baai_bge_base_en_v1_5.ids.json (local; often untracked)
    ├── qdrant_data/
    │   ├── .lock
    │   ├── meta.json
    │   └── collection/
    │       └── tenant_zerodha__baai_bge_base_en_v1_5/
    │           └── storage.sqlite
    └── golden/
        ├── DATA_CARD.md
        ├── FINAL_REPORT.md
        ├── MANIFEST.json
        ├── PLAN.md
        ├── TODO_LATER.md
        ├── queries.jsonl
        ├── review.csv
        ├── seeds.txt
        └── work/
            ├── phase01_pool.py
            ├── phase02_sample.py
            ├── phase3_cleanup.py
            ├── phase4_auto.py
            ├── phase4_critic.py
            ├── phase5_retrieve.py
            ├── phase6_finalize.py
            ├── phase6_review.py
            ├── assemble_candidates.py
            ├── gen_batch1.py … gen_batch7.py
            ├── gen_unans.py
            ├── r2_rewrite.py
            ├── repair_quotes.py
            ├── recon.json
            ├── source_pool.jsonl
            ├── sources.jsonl
            ├── candidates.jsonl
            ├── candidates_checked.jsonl
            ├── candidates_critic.jsonl
            ├── candidates_answerable_clean.json
            ├── candidates_answerable_repaired.json
            ├── review_candidates.jsonl
            ├── review_candidates_swap.json
            ├── unanswerable_checked.jsonl
            ├── rejects.jsonl
            ├── filtered.jsonl
            ├── page_classification.jsonl
            ├── quota_trim.json
            ├── h1_retrieval.json
            ├── h2_pairs.json
            ├── critic_edits.json
            ├── critic_rejects.jsonl
            ├── content_fixes.json
            ├── quote_repairs.json
            ├── r2_rewrites.json
            ├── phase3_cleanup_log.json
            ├── gen_batch1.json … gen_batch7.json
            ├── gen_unans.json
            ├── pool_pages.txt
            ├── pool_urls.txt
            ├── assign.txt
            ├── gen_assign.txt
            ├── gen_pages.txt
            ├── ga_00.txt … ga_06.txt
            ├── ga_all.txt
            ├── gp_00.txt … gp_09.txt
            ├── critic_compact.txt
            ├── critic_view.txt
            ├── h1_short.txt
            └── h1_view.txt
```

---

## 13. Quick commands

```powershell
# Qdrant
docker compose -f compose.qdrant.yaml up -d

# Upload Zerodha vectors (from notebooks/)
python migrate_qdrant.py

# Qdrant store tests
python test_qdrant_store.py

# GPU embedding smoke test (repo root)
python embedding_gpu.py
```

---

## 14. Document maintenance

When material progress happens, update **§3 Status dashboard**, **§5 Golden dataset**, **§9 Git state**, and **§12 Tree**. Bump **Last updated** at the top.
