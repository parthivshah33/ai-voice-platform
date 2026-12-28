# TODO later

From the development plan, section 7:

- Hybrid search
- Query rewriting
- Celery or Redis
- Postgres
- Kubernetes
- Longer memory
- Retrieval on partial transcripts
- PDFs
- Hinglish
- Automatic import checks

Also deferred:

- Remove `notebooks/golden/` after owner approval.
- Run Phase 2 retrieval smoke, DeepEval baselines, k/threshold sweeps, and the test split.
- MMR and reranker experiments.
- `quote_recall@k` and nDCG@k.
- Run generation evals after the owner has LLM credits and asks for a run.
- Approve draft GEval criteria and `evals/generation/behaviour.jsonl` before the first generation eval run.
- Choose the answer LLM and write that ADR.
- Optional agentic RAG, if the owner later chooses it. That would supersede A7.
- Optional agno-managed session history behind the `Turn` / `answer()` seams.
- A fuller voice agent.
- Voice, API, and dashboard.
- Compare a `fit_markdown` chunk variant if needed.
- Fine-tune generic crawler skip lists and page budgets after more client sites are onboarded.
- Replace tenant-specific cleaner rules (`support` host checks, Varsity comment cuts) with generic markdown chrome stripping.
- Full OpenAI production ingest after the owner provides `OPENAI_API_KEY`.
- Judge calibration sheet (`evals/golden/judge_calibration.csv`) after the owner runs retrieval evals.
