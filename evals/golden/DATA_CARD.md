# Golden dataset

Working eval file: `evals/golden/queries.jsonl`.

Each row has six columns:

- `golden_id`: row id written into eval results
- `tenant_id`: tenant passed to retrieval
- `input`: the question
- `expected_output`: the reference answer, or null when the question is unanswerable
- `answerable`: whether the site can answer the question
- `split`: `dev` or `test`

The working crawl is `data/zerodha/crawled_pages.jsonl`. Answerable rows were kept only when every source page URL from the full dataset is present in that crawl. Unanswerable rows were kept.

Current counts: 100 rows, 70 answerable, 30 unanswerable, 77 dev, 23 test.

Dropped ids, because a source page is missing from the latest crawl:

`g0009`, `g0010`, `g0019`, `g0021`, `g0022`, `g0023`, `g0024`, `g0025`, `g0027`, `g0028`, `g0029`, `g0030`, `g0031`, `g0032`, `g0035`, `g0037`, `g0040`, `g0041`, `g0048`, `g0051`, `g0052`, `g0053`, `g0054`, `g0055`, `g0056`, `g0068`, `g0069`, `g0072`, `g0073`, `g0078`, `g0079`, `g0080`, `g0081`, `g0082`, `g0095`, `g0097`, `g0098`, `g0099`, `g0100`, `g0101`, `g0102`, `g0103`, `g0106`, `g0107`, `g0111`, `g0112`, `g0114`, `g0117`, `g0137`, `g0138`

The full 150-row dataset, including statements, quotes, and build notes, is in `d:\Preparation\golden-dataset-full-backup-20261230`.
