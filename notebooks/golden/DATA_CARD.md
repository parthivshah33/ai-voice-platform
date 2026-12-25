# Data card: Zerodha chunk-independent golden dataset v1.0.0

## Purpose

This dataset evaluates the retriever of a multi-tenant RAG voice agent for tenant `zerodha`. Each golden is a query plus an expected answer. DeepEval Contextual Recall and Contextual Precision need `input`, `expected_output`, and the retrieved context. Those evals were deferred by the owner and are not part of this release.

## Chunk-independent design

A golden never stores a chunk ID, chunk index, or offset. Provenance is a page URL plus a verbatim quote per statement. Quotes are for review and drift checks only. They are not used for scoring. Changing chunk size, embeddings, or the reranker does not require relabelling. A re-crawl can invalidate a quote; that check is deferred.

## Corpus

- Source: `zerodha_crawled_pages.jsonl`, 226 pages (support 127, varsity 60, main 39).
- SHA-256: `f69ba82e59f96482ced0acde934a7fe4e4f1439cc1fd16edbf1d1408d05b0ccd`.
- Crawl time: 2026-12-18 23:27–23:31 IST.
- 1009 chunks from cleaned `raw_markdown`, used only for coverage clustering and later retrieval baselines. Not referenced by labels. Goldens were sampled against an earlier 1462-chunk index; labels stay valid because they store URL and quote only.
- Usable pages after dropping listings, login, demo, contact, short, and duplicate pages: 104. Support 75, main 22, varsity 8. 447 heading-delimited passages.
- Current index coverage on the 75 usable support articles: median article-body 5-shingle share in that page's chunks is 1.00. 2 of 75 articles are under 70%, both short pages whose raw body still includes ticket chrome. Numbered procedure steps in those article bodies: 212 of 212 appear in the cited page's chunks.

### Logged corpus issues

- Resolved 25 Dec 2026: chunks previously followed `fit_markdown`, which dropped numbered procedure steps, and exact-text dedup later dropped shared tables from near-duplicate charge pages. The index now chunks cleaned `raw_markdown` and keeps identical tables on distinct article URLs.
- Exact duplicate URLs exist (http vs https, query-string copies). Near-duplicates include `open-account` vs `open-account?c=ZMPVAR`, and society/trust/partnership charge pages.
- Varsity chapter pages contain large comment threads.
- The crawl is skewed toward NRI, HUF, and corporate account opening. Funds and withdrawal articles are mostly listing pages.
- `golden/seeds.txt` has no real customer questions, so R2 uses the default caps.

## Sampling and quotas

Sources were sampled from full pages, stratified by section and KMeans cluster (k about 20, seed 42) over mean-pooled chunk embeddings per URL. Clustering stratified sampling only.

Final set: 150 goldens, 120 answerable and 30 unanswerable.

| query_type | count |
|---|---:|
| factual_lookup | 22 |
| howto_procedure | 28 |
| definition_concept | 18 |
| troubleshooting | 14 |
| numeric_policy | 16 |
| multi_fact | 14 |
| ambiguous_underspecified | 8 |
| indomain_not_covered | 10 |
| advice_seeking | 6 |
| other_broker | 6 |
| unrelated | 8 |

Style: clean_written 56, spoken_conversational 54, short_keyword 20, noisy 20. Noisy is 13%, below the 20% style target, because noisy variants count toward query-type quotas.

Section: support 81, main 24, varsity 15, unanswerable 30. Section weights were shifted toward support because only 8 Varsity pages are usable. Varsity still has 15 goldens.

Split: dev 103, test 47, grouped by source URL. No source URL appears in both splits. Each noisy variant stays with its base.

## Hard rules

- R1: page URL and verbatim quote only.
- R2: answerable queries have overlap_ratio <= 0.85 and longest_shared_run < 6 against the assigned passage.
- R4: queries are 4–25 words and self-contained.
- R5: at most one noisy variant per base, same expected answer, same split.
- E1–E2: 1–5 statements, each <= 30 words, total <= 60, none pronoun-leading.
- E3/E8: every quote is a normalised substring of the stored raw page markdown and <= 300 characters. 331 quotes checked.
- E7: every multi_fact golden has >= 3 statements from >= 2 URLs. Three multi_fact goldens had fallen to 2 statements after the critic removed an adjacent statement. The grounded third statement was restored before release so E7 holds. Those restored statements are adjacent to the question and can make precision slightly less strict: g0093, g0100, g0102.
- H1: unanswerable candidates were checked against dense and BM25 top-10. Two MTF-interest rows were reclassified as answerable because the charges page states the rate.
- H2: no unrelated query pair has cosine > 0.92. Noisy variants are near-duplicates of their own base by design and are exempt from that comparison.
- H3: URL-grouped dev/test split.
- H6: no chunk IDs, indexes, or offsets, and no chunk_id value from the chunk file appears in `queries.jsonl`.
- H5: 48 goldens are time-sensitive (charges, margins, limits, timings, dates).

## Review status

The owner declined line-by-line review and asked that all 150 rows be marked accept. `review.csv` has `verdict=accept` and `notes=bulk-accepted by owner`. In `queries.jsonl`, `provenance.human_reviewed` is `false`, `reviewer_verdict` is `accept`, and `review_mode` is `bulk_accepted_by_owner`. This is not a line-by-line human review.

## Known limitations

- Synthetic queries are easier than real spoken queries.
- Single-turn and English only.
- 48 time-sensitive facts can drift after a re-crawl.
- Expected answers define relevance, so their quality is the ceiling of the benchmark.
- No LLM judge has been run, so judge variance is unmeasured.
- Bulk acceptance means statement quality was checked by scripts and an in-session critic, not by the owner.
