# Judge cost notes

These notes are for the next owner-requested eval. No retrieval or generation eval was run while writing them.

Judge: OpenAI `gpt-6-luna`, `reasoning_effort: low`. Prices used here: $0.10 / 1M input, $0.01 / 1M cached input, $0.125 / 1M cache write, $0.50 / 1M output. Token counts use `o200k_base`.

Working set: 100 goldens, 77 dev, 56 answerable dev rows. Retrieval `top_k` is 5. Extra judge calls for reasons are off.

## Stable prefix tokens

DeepEval instruction prefixes are under the 1,024-token cache minimum, so reused metric prompts are padded with the same metric instructions.

| Prompt                        | Raw prefix | Padded prefix | Cached                 |
| ----------------------------- | ---------: | ------------: | ---------------------- |
| Contextual Recall verdicts    |        287 |          1208 | yes                    |
| Contextual Precision verdicts |        343 |          1069 | yes                    |
| Contextual Relevancy verdicts |        350 |          1090 | yes, if turned back on |
| Faithfulness truths           |        236 |          1260 | yes                    |
| Faithfulness claims           |        291 |          1224 | yes                    |
| Faithfulness verdicts         |        329 |          1027 | yes                    |
| Answer Relevancy statements   |        245 |          1040 | yes                    |
| Answer Relevancy verdicts     |        317 |          1325 | yes                    |
| GEval evaluation results      |        429 |          1325 | yes                    |

The changing question, expected answer, answer, and chunks stay after the cache breakpoint.

## Dev-split estimate

This estimate uses one median retrieval context of five chunks, about 1,170 tokens, and 300 output tokens per judge call. Real output will vary with low-reasoning traces.

- Retrieval eval: 56 answerable questions × Contextual Recall and Contextual Precision = 112 judge calls. About $0.03.
- Generation eval judge: up to 336 calls, 56 answerable questions × 6 (3 faithfulness, 2 answer relevancy, 1 correctness). About $0.07. This does not include the answer model. Each refusal on an answerable question saves 6 calls.
- If Contextual Relevancy is turned back on with `top_k: 5`, it adds about one judge call per retrieved chunk, including unanswerable rows.

`gpt-6-luna` is metered, so judge tokens bill against prepaid credit. Read the live usage fields in `metrics.json` after a real run: `input_tokens`, `cached_tokens`, `cache_write_tokens`, and `output_tokens`.
