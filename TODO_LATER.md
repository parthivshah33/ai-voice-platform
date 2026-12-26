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
- Generation, voice, API, and dashboard.
- Compare a `fit_markdown` chunk variant if needed.
- Fine-tune generic crawler skip lists and page budgets after more client sites are onboarded.
- Replace tenant-specific cleaner rules (`support` host checks, Varsity comment cuts) with generic markdown chrome stripping.
- Full OpenAI production ingest after the owner provides `OPENAI_API_KEY`.
- Judge calibration sheet (`evals/golden/judge_calibration.csv`) after the owner runs retrieval evals.
