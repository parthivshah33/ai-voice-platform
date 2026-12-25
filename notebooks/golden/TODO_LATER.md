# TODO later

Deferred by the owner ("ignore eval steps as of now"):

- Implement and run `eval/run_eval.py` (Tier 0 quote recall and Tier 1 DeepEval Contextual Recall / Precision).
- Implement and run `eval/check_drift.py`.
- Produce `golden/judge_calibration.csv`.

Other improvements:

- Line-by-line human review is still outstanding. The current release is bulk-accepted, with `human_reviewed: false`.
- Collect real voice/support questions into `golden/seeds.txt` and recalibrate R2 caps.
- Investigate numbered procedure steps missing from chunks / fit_markdown.
- Add Hinglish and multi-turn slices.
- Noisy style is 13%, below the 20% target.
