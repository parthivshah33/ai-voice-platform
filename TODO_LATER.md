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
- Run generation evals when the owner asks (OpenAI prepaid credit; see `docs/owner-openai.md` for caps).
- Approve the draft GEval correctness rubric in `evals.yaml` and `evals/generation/behaviour.jsonl` before the first generation eval run.
- Set per-metric `thresholds` in `evals.yaml` after the baseline.
- Recognize reworded refusals in generation evals, add a runner for `behaviour.jsonl`, and spot-check scores with a different judge model.
- Choose the answer LLM and write that ADR.
- Apply `llm.yaml` resilience: honor timeout, retry transient 429/5xx up to `max_retries`, then use the fallback provider/model if set. Production fallback, if enabled, must also be OpenAI.
- Phase 4 follow-ups are tracked in [the voice walkthrough](docs/phase-4.md). After that, consider word timing, prompt cache measurements, longer context compaction, multi-source questions and hand-curated passages. Keep the standalone generation `reply()` and history helpers as the retrieve-first baseline.
- A fuller voice agent.
- Voice, API, and dashboard.
- Compare a `fit_markdown` chunk variant if needed.
- Fine-tune generic crawler skip lists and page budgets after more client sites are onboarded.
- Replace tenant-specific cleaner rules (`support` host checks, Varsity comment cuts) with generic markdown chrome stripping.
- Full OpenAI production ingest when the owner switches `EMBEDDING_PROVIDER=openai` (`OPENAI_API_KEY` is set; see `docs/owner-openai.md`).
- Gemini ingest when the owner switches `EMBEDDING_PROVIDER=gemini` (new collection; do not mix with BGE or OpenAI vectors).
- Judge calibration sheet (`evals/golden/judge_calibration.csv`) after the owner runs retrieval evals.
- Restore a quote drift check from the full golden backup at `d:\Preparation\golden-dataset-full-backup-20261230`.
- Detect when a client's website documents change.
