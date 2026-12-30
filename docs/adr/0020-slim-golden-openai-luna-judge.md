# 0020. Slim golden dataset and OpenAI Luna eval judge

- Status: Accepted
- Date: 2026-12-30
- Plan ref: A13, A16, Phase 2, Phase 3

## Context

The working golden set had to match the crawl already stored in Qdrant. The previous 150-row file included source quotes and pages that are missing from the latest crawl. Retrieval and generation evals also needed a cheaper judge path before the owner spends the remaining OpenAI prepaid credit.

## Decision

Keep `data/zerodha/crawled_pages.jsonl` as the working crawl. Drop answerable golden rows whose source pages are missing from that crawl. Keep the remaining rows with six columns only. Score retrieval with Contextual Recall and Contextual Precision, and leave Contextual Relevancy available but off. Use OpenAI `gpt-6-luna` with low reasoning as the development eval judge. Cache each metric's stable instruction prefix with an explicit OpenAI cache breakpoint, and leave the question and chunks uncached.

## Consequences

- The working golden file has 100 rows. The full 150-row set stays in the external backup.
- `top_k` is 5 for retrieval, generation, and evals.
- Quote drift checks are deferred.
- A paid eval still needs an owner request and a cost estimate from `evals/judge_cost_notes.md`.

## Alternatives considered

- Keep the older crawl and rebuild Qdrant. Rejected because the current collection already matches the latest crawl.
- Keep all 150 rows and score against missing pages. Rejected because those answers cannot be retrieved from the current corpus.
