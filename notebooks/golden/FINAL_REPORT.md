# Final report: Zerodha golden dataset v1.0.0

Stopped after dataset finalization. Eval steps were skipped because the owner said to ignore them for now.

## Counts

| Slice | Count |
|---|---:|
| Total | 150 |
| Answerable | 120 |
| Unanswerable | 30 |
| dev / test | 103 / 47 |
| time_sensitive | 48 |

| query_type | n | style | n | section | n |
|---|---:|---|---:|---|---:|
| factual_lookup | 22 | clean_written | 56 | support | 81 |
| howto_procedure | 28 | spoken_conversational | 54 | main | 24 |
| definition_concept | 18 | short_keyword | 20 | varsity | 15 |
| troubleshooting | 14 | noisy | 20 | none (unanswerable) | 30 |
| numeric_policy | 16 | | | | |
| multi_fact | 14 | | | | |
| ambiguous_underspecified | 8 | | | | |
| indomain_not_covered | 10 | | | | |
| advice_seeking | 6 | | | | |
| other_broker | 6 | | | | |
| unrelated | 8 | | | | |

Answerable goldens by cluster: 0:13, 1:6, 2:1, 5:9, 6:1, 7:14, 8:5, 9:10, 10:13, 12:6, 13:12, 14:10, 15:2, 17:10, 18:6, 19:2. Every cluster with at least 5% of kept pages (0, 7, 8, 9, 10, 13, 17) has at least 2 goldens.

Statement counts, answerable: 1 statement 8, 2 statements 32, 3 statements 61, 4 statements 19. Mean about 2.76. Share with >= 2 statements: 93.3%.

Lexical overlap, answerable, against the assigned passage: min 0.00, p25 0.43, median 0.60, p75 0.75, max 0.83, mean 0.57. Longest shared run: 0:1, 1:30, 2:41, 3:24, 4:15, 5:9. No seeds, so caps stayed at overlap 0.85 and run 6.

## Rejects

| Reason | n |
|---|---:|
| quota_trim | 53 |
| noisy_quota_trim | 15 |
| noisy base not kept / noisy base trimmed | 4 |
| H2 same intent | 6 |
| critic incomplete answer | 3 |

H1: 50 unanswerable candidates checked with exact BGE and BM25 top-10. Two MTF-interest rows were reclassified as numeric_policy. The rest stayed unanswerable.

## Review

150 rows bulk-accepted by the owner. Edited 0, rejected 0. `human_reviewed` is false. `review_mode` is `bulk_accepted_by_owner`.

## Acceptance checklist

| Check | Result |
|---|---|
| >= 100 goldens (target 150) | PASS (150) |
| Every golden human_reviewed: true | FAIL (bulk-accepted; human_reviewed is false) |
| Quotas within +/-20% per query_type | PASS |
| Style/section mix reported | PASS |
| >= 50% of answerable goldens have >= 2 statements | PASS (93.3%) |
| Quotes verbatim, statements <= 30 words, no pronoun-leading statements | PASS |
| H6 chunk independence | PASS |
| Unanswerable verified per H1 | PASS (agent verification; owner did not inspect rows) |
| Lexical overlap reported; no R2 violations | PASS |
| No duplicate queries except noisy vs own base; noisy <= 1 per base and same split | PASS |
| URL-grouped split | PASS |
| MANIFEST.json and DATA_CARD.md written | PASS |
| check_drift.py clean on current crawl | DEFERRED |
| Baseline Tier 0 + Tier 1 with CIs | DEFERRED |
| judge_calibration.csv | DEFERRED |

## Assumptions

- R2 uses the assigned passage, not the whole page.
- Noisy variants are exempt from H2 against their own base.
- Unanswerable queries have no source passage, so R2 is not applied to them.
- E8 is checked against `raw_markdown`. Quotes that crossed markdown links store the exact raw span, including link syntax, when it is <= 300 characters.
- `derived_from` stores the base `golden_id`.

## Known limitations

Synthetic bias, single-turn, English-only, 48 time-sensitive items, unmeasured LLM-judge variance, and expected answers as the ceiling of relevance. Bulk acceptance is weaker evidence than line-by-line review. Three multi_fact answers include a restored adjacent statement.

## Next improvements

1. Owner spot-check of the 30 unanswerable rows and the three restored multi_fact answers.
2. Run `eval/check_drift.py` against the pinned crawl, then the Tier 0 and Tier 1 baseline.
3. Produce `judge_calibration.csv` on 30 goldens.
4. Add real customer questions to `seeds.txt` and recalibrate R2.
5. Numbered procedure steps and article tables are now kept in the v2.1 `raw_markdown` chunk index. Re-run retrieval evals against that index before interpreting recall.
