"""Generation eval mapping and custom metrics without running evals."""
import unittest
from types import SimpleNamespace

from evals.bootstrap import ensure_import_paths

ensure_import_paths()

from evals.deepeval_adapter import generation_metrics_for_record, test_case_fields
from evals.generation.metrics import is_refusal, refusal_rates
from evals.golden_loader import GoldenRecord
from evals.run_eval import build_parser
from voicerag.core.config import load_evals_config
from voicerag.core.models import Chunk, RetrievalResult, ScoredChunk


def _record(**overrides) -> GoldenRecord:
    payload = {
        "golden_id": "g1",
        "tenant_id": "zerodha",
        "input": "delivery brokerage",
        "expected_output": "Equity delivery is free.",
        "answerable": True,
        "split": "dev",
    }
    payload.update(overrides)
    return GoldenRecord(**payload)


def _result() -> RetrievalResult:
    chunk = Chunk(
        chunk_id="c1",
        tenant_id="zerodha",
        source_type="website",
        url="https://example.com/charges",
        title="Charges",
        context="Charges",
        text="Equity delivery is free.",
        tokens=4,
        chunk_index=0,
    )
    return RetrievalResult(
        query="delivery brokerage",
        chunks=[ScoredChunk(chunk=chunk, score=0.9)],
        is_confident=True,
    )


class GenerationAdapterTests(unittest.TestCase):
    def test_generation_test_case_keeps_actual_output(self) -> None:
        fields = test_case_fields(_record(), _result(), actual_output="Equity delivery is free.")
        self.assertEqual(fields["actual_output"], "Equity delivery is free.")

    def test_generation_metrics_skip_unanswerable_rows(self) -> None:
        names = generation_metrics_for_record(
            _record(answerable=False, expected_output=None),
            ["faithfulness", "answer_relevancy", "correctness"],
        )
        self.assertEqual(names, [])

    def test_evals_yaml_lists_generation_metrics_and_draft_criteria(self) -> None:
        config = load_evals_config()
        self.assertEqual(config.generation_metrics, ["faithfulness", "answer_relevancy", "correctness"])
        self.assertTrue(config.geval_correctness_criteria)


class RefusalMetricTests(unittest.TestCase):
    def test_refusal_detects_skipped_llm_or_configured_text(self) -> None:
        self.assertTrue(is_refusal("I don't know.", refusal_text="I don't know.", llm_skipped=False))
        self.assertTrue(is_refusal("anything", refusal_text="I don't know.", llm_skipped=True))
        self.assertFalse(is_refusal("Equity delivery is free.", refusal_text="I don't know.", llm_skipped=False))

    def test_refusal_rates_from_fixture_rows(self) -> None:
        rows = [
            {"answerable": False, "refused": True},
            {"answerable": False, "refused": False},
            {"answerable": True, "refused": True},
            {"answerable": True, "refused": False},
        ]
        rates = refusal_rates(rows)
        self.assertEqual(rates["refusal_accuracy"], 0.5)
        self.assertEqual(rates["false_refusal_rate"], 0.5)


class GenerationCliWiringTests(unittest.TestCase):
    def test_parser_accepts_generation_and_full_stages(self) -> None:
        parser = build_parser()
        self.assertEqual(parser.parse_args(["--stage", "generation"]).stage, "generation")
        self.assertEqual(parser.parse_args(["--stage", "full"]).stage, "full")

    def test_run_eval_source_no_longer_blocks_generation_stage(self) -> None:
        from pathlib import Path

        source = Path(__file__).resolve().parents[1] / "run_eval.py"
        text = source.read_text(encoding="utf-8")
        self.assertNotIn("Generation evals are Phase 3", text)
        self.assertIn("run_generation_eval", text)


if __name__ == "__main__":
    unittest.main()
