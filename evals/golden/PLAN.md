# Golden dataset plan (Phases 0-6)

Tenant: zerodha. Seed: 42. Status: stopped at the Phase 6 human-review gate. Phase 7 has not been run.

Corpus update 25 Dec 2026: the retrieval index was rebuilt from cleaned `raw_markdown` (1009 chunks). Phase 0 numbers below still describe the earlier 1462-chunk `fit_markdown` index used while sampling. Goldens remain valid because they store URL and quote only.

## Phase 0 recon

- Crawl: 226 pages. Sections by URL: support 127, varsity 60, main 39.
- crawled_at: 2026-12-18T17:57:44Z to 2026-12-18T18:01:13Z (23:27-23:31 IST).
- Crawl SHA-256: f69ba82e59f96482ced0acde934a7fe4e4f1439cc1fd16edbf1d1408d05b0ccd
- Raw word-count quantiles: min 15, p25 408, median 615, p75 899, p90 2401, max 134935 (Varsity comment threads).
- fit_markdown is empty on 13 pages and is much shorter than raw (median 224 vs 615 words).
- Chunks: 1462. By section: varsity 1194, support 176, main 92. Embeddings (1462, 768), ids aligned to chunk_id.
- Usable pages after dropping short, listing, login, demo, contact and duplicate pages: 105 kept records, of which the near-duplicate open-account?c=ZMPVAR was excluded from sampling, leaving 104. Kept by section: support 75, main 22, varsity 8.
- Drop reasons: support_listing 38, varsity_listing 44, duplicate_of 14, demo_app_ui 6, too_short_raw<150 6, login_page 5, too_short_body<50 5, contact_form 2, too_short_body<150 1.
- Passages: 447 (support 254, main 149, varsity 44).

### Data issues (reported, not silently fixed)

1. Resolved 25 Dec 2026. The earlier 1462-chunk index largely followed fit_markdown and dropped numbered procedure steps (median article-body 5-shingle coverage about 0.60; 83 of 328 numbered step lines present). The current 1009-chunk index uses cleaned raw_markdown and per-URL dedup. On the 75 usable support articles, numbered steps are 212/212 in the cited page chunks, and median 5-shingle coverage is 1.00.
2. Exact duplicate URL groups exist (http vs https, query-string variants, repeated support articles).
3. Near-duplicates: open-account vs open-account?c=ZMPVAR; society/trust/partnership charge pages.
4. Varsity chapter pages contain large comment threads. Comments were not used as answer sources where avoidable, but some comment text remains in stored markdown.
5. Some canonical Varsity chapters have no chunks because the indexed copies were query-string duplicates. Clustering used an alias or encoded body for those pages.
6. The crawl is skewed toward NRI, HUF and corporate account opening. Funds and withdrawal articles are mostly listing pages, not article bodies.
7. golden/seeds.txt was absent in the project. A prior package under Downloads had only a comment template. Default R2 caps were used.

## Quota and section adjustments

Section weights were changed from support 45% / main 30% / varsity 25% to about support 60% / main 25% / varsity 15%, because only 8 Varsity pages are usable and the agent is customer-facing. Varsity still has >= 30 chunks, so the review set keeps 15 Varsity goldens.

Query-type labels describe the written query, not only the sampled source. Earlier generation overrides had pushed factual_lookup and numeric_policy up and ambiguous_underspecified down. Labels were corrected by intent before the quota trim.

## Assumptions

- R2 is measured against the assigned heading-delimited passage, not the whole page. Whole-page overlap is inflated by repeated navigation and domain terms.
- Noisy variants are controlled perturbations of a base query. They are exempt from the H2 cosine > 0.92 rule against their own base, because R5 requires them to keep the same intent. No unrelated pair in the review set exceeds 0.92.
- Unanswerable queries have no source passage, so R2 is not applied to them.
- E8 checks raw_markdown. Quotes copied from a link-stripped reading view were restored to the exact raw span, including markdown link syntax, when that span is <= 300 characters. One Kill-switch quote exceeded 300 characters because the stored link URL is duplicated; that statement was dropped as unsupported by the shortened quote.
- Style "noisy" is assigned only to derived variants.
- Human review has not happened. Every row in review.csv has human_reviewed unset and a blank verdict.

## Review set

150 rows in golden/review.csv. See work/review_candidates.jsonl for the full records.
