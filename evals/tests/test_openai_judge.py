"""Prompt-cache helpers for the OpenAI eval judge."""
import unittest
from types import SimpleNamespace

from evals.bootstrap import ensure_import_paths

ensure_import_paths()

from evals.openai_judge import (
    count_tokens,
    padding_pays,
    prepare_cached_prompt,
    split_metric_prompt,
    usage_from_completion,
)


RECALL_PROMPT = """For EACH sentence in the given expected output below, determine whether the statement can be attributed to the nodes of retrieval contexts. Please generate a list of JSON with two keys: verdict and reason.
The verdict key should STRICTLY be either a yes or no. Answer yes if the statement can be attributed to any parts of the retrieval context, else answer no.
The reason key should provide a reason why to the verdict. In the reason, you should aim to include the node counts in the retrieval context that is attributed to said statement. You should also aim to quote the specific part of the retrieval context to justify your verdict, but keep it extremely concise.
IMPORTANT: Please make sure to only return in JSON format, with the verdicts key as a list of JSON objects, each with two keys: verdict and reason.
Since you are going to generate a verdict for each sentence, the number of verdicts SHOULD BE STRICTLY EQUAL to the number of sentences in expected output.
Example Input: ignore this header
Expected Output:
Equity delivery is free.

Retrieval Context:
chunk a

JSON:
"""


class OpenAIJudgeCacheTests(unittest.TestCase):
    def test_split_keeps_example_headers_in_the_prefix(self) -> None:
        prefix, suffix = split_metric_prompt(RECALL_PROMPT)
        self.assertIn("Example Input:", prefix)
        self.assertTrue(suffix.startswith("Expected Output:"))
        self.assertIn("Equity delivery is free.", suffix)

    def test_short_prefix_is_padded_when_reuse_pays(self) -> None:
        prefix, suffix, use_cache = prepare_cached_prompt(RECALL_PROMPT, default_reuses=56)
        self.assertTrue(use_cache)
        self.assertGreaterEqual(count_tokens(prefix), 1024)
        self.assertTrue(suffix.startswith("Expected Output:"))

    def test_one_shot_prompt_is_not_padded(self) -> None:
        prompt = (
            "Given an evaluation criteria, generate 3-4 concise evaluation steps based on the criteria below.\n"
            "Evaluation Criteria:\nMatch the expected facts.\n"
        )
        prefix, suffix, use_cache = prepare_cached_prompt(prompt, default_reuses=56)
        self.assertFalse(use_cache)
        self.assertEqual(suffix, "")
        self.assertLess(count_tokens(prefix), 1024)

    def test_padding_does_not_pay_for_two_reuses_of_a_short_prefix(self) -> None:
        self.assertFalse(padding_pays(300, 1024, 2))
        self.assertTrue(padding_pays(300, 1024, 56))
        self.assertFalse(padding_pays(40, 1024, 56))

    def test_usage_from_completion_reads_cache_fields(self) -> None:
        completion = SimpleNamespace(
            usage=SimpleNamespace(
                prompt_tokens=1200,
                completion_tokens=40,
                prompt_tokens_details=SimpleNamespace(cached_tokens=1024, cache_write_tokens=0),
            )
        )
        usage = usage_from_completion(completion)
        self.assertEqual(usage["input_tokens"], 1200)
        self.assertEqual(usage["cached_tokens"], 1024)
        self.assertEqual(usage["cache_write_tokens"], 0)
        self.assertEqual(usage["output_tokens"], 40)


if __name__ == "__main__":
    unittest.main()
