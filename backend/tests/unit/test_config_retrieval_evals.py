"""Retrieval and eval config loaders."""
import os
import unittest
from unittest.mock import patch

from voicerag.core import config as config_module
from voicerag.core.config import load_evals_config, load_retrieval_config
from voicerag.core.errors import ConfigError


class RetrievalEvalConfigTests(unittest.TestCase):
    def test_retrieval_yaml_loads_top_k_and_null_threshold(self) -> None:
        config = load_retrieval_config()
        self.assertEqual(config.top_k, 5)
        self.assertEqual(config.fetch_k, 5)
        self.assertIsNone(config.confidence_threshold)
        self.assertFalse(config.mmr_enabled)
        self.assertFalse(config.reranker_enabled)

    def test_evals_yaml_maps_current_golden_columns(self) -> None:
        with patch.dict(os.environ, {"APP_ENV": "development"}, clear=False):
            config = load_evals_config()
        self.assertEqual(config.golden.path, "evals/golden/queries.jsonl")
        self.assertEqual(config.golden.crawl_path, "data/zerodha/crawled_pages.jsonl")
        self.assertEqual(config.golden.columns.input, "input")
        self.assertEqual(
            set(config.golden.columns.model_dump()),
            {"golden_id", "tenant_id", "input", "expected_output", "answerable", "split"},
        )
        self.assertEqual(config.metrics, ["contextual_recall", "contextual_precision"])
        self.assertNotIn("contextual_relevancy", config.metrics)
        self.assertNotIn("quote_recall", config.metrics)
        self.assertEqual(config.judge.provider, "openai")
        self.assertEqual(config.judge.model_id, "gpt-6-luna")
        self.assertEqual(config.judge.reasoning_effort, "low")
        self.assertEqual(config.judge.api_key_env, "OPENAI_API_KEY")
        self.assertEqual(config.deepeval_version, "4.3.7")
        self.assertTrue(config.geval_correctness.evaluation_steps)
        self.assertTrue(config.geval_correctness.rubric)

    def _load_with(self, **overrides):
        original = config_module._read_yaml

        def fake_read(path):
            data = original(path)
            return {**data, **overrides} if path.name == "evals.yaml" else data

        with patch.dict(os.environ, {"APP_ENV": "development"}, clear=False):
            with patch.object(config_module, "_read_yaml", fake_read):
                return load_evals_config()

    def test_thresholds_accept_numbers_and_null(self) -> None:
        config = self._load_with(thresholds={"correctness": 0.75, "faithfulness": None})
        self.assertEqual(config.thresholds, {"correctness": 0.75, "faithfulness": None})

    def test_invalid_eval_settings_are_rejected(self) -> None:
        def level(start, end):
            return {"score_range": [start, end], "expected_outcome": "outcome"}

        def rubric(*levels, steps=("step",)):
            return {"geval_correctness": {"evaluation_steps": list(steps), "rubric": list(levels)}}

        invalid = [
            {"thresholds": {"correctness": 1.5}},
            {"thresholds": {"correctness": -0.1}},
            {"thresholds": {"correctnes": 0.5}},
            {"geval_correctness": None},
            rubric(level(0, 0), level(1, 1), steps=()),
            rubric(level(0, 0), level(1, 1), steps=(" ",)),
            rubric(level(1, 1), level(0, 0)),
            rubric(level(0, 2), level(2, 3)),
            rubric(level(0, 0), level(2, 2)),
            rubric(level(0, 0)),
            rubric(level(0, 11)),
            {"generation_eval": {"max_answer_words": 0}},
            {"generation_eval": {"max_consecutive_errors": 0}},
        ]
        for overrides in invalid:
            with self.subTest(overrides=overrides), self.assertRaises(ConfigError):
                self._load_with(**overrides)


if __name__ == "__main__":
    unittest.main()
