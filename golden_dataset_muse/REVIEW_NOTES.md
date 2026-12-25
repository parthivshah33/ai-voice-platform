# Golden dataset — review gate (2026-12-25)
Dataset only, no evaluation run. Corpus: zerodha_crawled_pages.jsonl uploaded by owner
(226 pages, crawled 2026-12-18, sha256 f69ba82e59f96482ced0acde934a7fe4e4f1439cc1fd16edbf1d1408d05b0ccd).
No chunks/embeddings were provided: no KMeans clusters (cluster_id null), unanswerable
verification was BM25-only over page windows (no dense retriever).

## Funnel
169 answerable candidates generated from page text (never chunks)
-> 139 passed automatic checks (30 rejected for lexical overlap, queries reworded, answers untouched)
-> 8 dropped (Varsity source was reader comments only, no article body)
-> critic pass on 131 (only 25 full-pass; dominant fails: narrowness, quote-scope)
-> repair pass on 161 (quotes expanded/trimmed, extra statements dropped, missing facts added)
-> 161/161 pass automatic checks incl. 100% verbatim quotes vs full crawl
-> selected 96 base + 24 noisy variants + 30 unanswerable = 150 review rows
Unanswerable: 34 candidates, BM25 top-5 judged, 1 dropped (password reset is answered in Terms), 33 kept, trimmed to 30.

## Final mix vs target
Types: factual 24/22, howto 24/28, definition 19/18, troubleshooting 13/14, numeric 17/16,
multi_fact 14/14, ambiguous 9/8, indomain 11/10, advice 6/6, other_broker 6/6, unrelated 7/8.
Answerable 120, unanswerable 30. All answerable have >=2 statements (mean 2.97).
Style: clean 67, spoken 53, noisy 24, short_keyword 6 (short under target).
Section: support 102, main 31, varsity 17 (support-heavy: crawl skew + unanswerable counted as support;
varsity limited to 11 usable chapters, several comment-only in fit_markdown).
Split proposed: dev 102 / test 48, URL-grouped, noisy variants with base.

## Known data problems (report, not patched)
- Support crawl skewed: 66/85 articles account-opening (HUF/NRI/non-individual); few funds/trading FAQs.
- 52 duplicate pages; varsity fit_markdown interleaves comments; charge tables missing from
  extracted text on several non-individual charges pages (answers use surviving prose, flagged).
- One source conflict: HUF opening "completely free" vs charges page "opening charges are higher".
- Critic strictness varied by batch; repair pass applied uniformly, human review is the real gate.

## Review instructions
Fill verdict = accept | edit | reject per row (~30-45s/row, noisy rows faster).
Check: (1) answer correct+complete per site, (2) statements atomic+standalone,
(3) query realistic as spoken customer question. For edit, fill edited_query and/or
edited_expected_output. Return the file; finalize then writes queries.jsonl + MANIFEST + DATA_CARD.
