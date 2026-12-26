"""Retrieval and eval config loaders."""
import unittest

from voicerag.core.config import load_evals_config, load_retrieval_config


class RetrievalEvalConfigTests(unittest.TestCase):
    def test_retrieval_yaml_loads_notebook_top_k_and_null_threshold(self) -> None:
        config = load_retrieval_config()
        self.assertEqual(config.top_k, 20)
        self.assertIsNone(config.confidence_threshold)
        self.assertFalse(config.mmr_enabled)
        self.assertFalse(config.reranker_enabled)

    def test_evals_yaml_maps_current_golden_columns(self) -> None:
        config = load_evals_config()
        self.assertEqual(config.golden.path, "evals/golden/queries.jsonl")
        self.assertEqual(config.golden.columns.input, "input")
        self.assertEqual(config.golden.statement_columns.quote, "quote")
        self.assertEqual(
            config.metrics,
            ["contextual_recall", "contextual_precision", "contextual_relevancy"],
        )
        self.assertNotIn("quote_recall", config.metrics)
        self.assertEqual(config.judge.model_id, "z-ai/glm-5.3:free")
        self.assertEqual(config.deepeval_version, "4.3.7")


if __name__ == "__main__":
    unittest.main()
