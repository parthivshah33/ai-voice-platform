"""Generation eval mapping and custom metrics without running evals."""
import asyncio
import json
import logging
import tempfile
import unittest
from contextlib import ExitStack
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from evals.bootstrap import ensure_import_paths

ensure_import_paths()

from evals import results
from evals import run_eval as cli
from evals.deepeval_adapter import generation_metrics_for_record, test_case_fields
from evals.generation import run_eval as runner
from evals.generation.metrics import answer_length_fields, is_refusal, length_and_latency, refusal_rates
from evals.golden_loader import GoldenRecord
from evals.run_eval import build_parser
from voicerag.core.config import GenerationEvalConfig, load_evals_config, load_generation_config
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

    def test_evals_yaml_lists_generation_metrics_and_rubric(self) -> None:
        config = load_evals_config()
        self.assertEqual(config.generation_metrics, ["faithfulness", "answer_relevancy", "correctness"])
        self.assertIsNotNone(config.geval_correctness)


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


def _config():
    return load_evals_config().model_copy(
        update={
            "thresholds": {"correctness": 0.75},
            "generation_eval": GenerationEvalConfig(max_answer_words=10, max_consecutive_errors=2),
            "bootstrap_samples": 10,
        }
    )


def _answer(text: str = "Equity delivery is free.") -> dict:
    return {
        "result": _result(),
        "answer": text,
        "llm_skipped": False,
        "answer_length": len(text),
        "ttft_ms": 100.0,
        "latency_ms": 200.0,
        "retrieval_context": ["Equity delivery is free."],
    }


class StubMetric:
    score = 0.5
    reason = None

    def __init__(self, fail: bool = False) -> None:
        self.fail = fail

    def measure(self, test_case) -> None:
        if self.fail:
            raise RuntimeError("judge down")


class GenerationRunnerTests(unittest.TestCase):
    def setUp(self) -> None:
        self.config = _config()
        self.generation = load_generation_config().model_copy(update={"refusal_text": "I don't know."})
        self.calls: list[str] = []
        quiet = logging.getLogger("quiet")
        quiet.disabled = True
        patcher = patch("evals.run_log.get_eval_logger", return_value=quiet)
        patcher.start()
        self.addCleanup(patcher.stop)

    def _score(self, rows, fail=False, **kwargs):
        def factory(name, judge):
            self.calls.append(name)
            return StubMetric(fail)

        return runner.score_generation_rows(
            rows,
            self.config,
            self.generation,
            metric_factory=factory,
            test_case_factory=lambda fields: SimpleNamespace(**fields),
            **kwargs,
        )

    def test_refusal_scores_zero_without_judge(self) -> None:
        row = {**_answer("I don't know."), "record": _record()}
        scored = self._score([row])[0]
        self.assertEqual(self.calls, [])
        self.assertEqual(list(scored["metrics"]), ["correctness"])
        self.assertEqual(scored["metrics"]["correctness"]["score"], 0.0)
        self.assertIs(scored["metrics"]["correctness"]["passed"], False)
        self.assertEqual(self._score([row], skip_deepeval=True)[0]["metrics"], {})

    def test_rows_include_review_fields(self) -> None:
        scored = self._score([{**_answer(), "record": _record()}])[0]
        self.assertEqual(scored["input"], "delivery brokerage")
        self.assertEqual(scored["expected_output"], "Equity delivery is free.")
        self.assertEqual(scored["answer_words"], 4)

    def test_scoring_stops_after_consecutive_errors(self) -> None:
        rows = [{**_answer(), "record": _record(golden_id=f"g{i}")} for i in range(4)]
        with self.assertLogs("evals", level="ERROR"):
            scored = self._score(rows, fail=True)
        self.assertEqual(len(scored), 2)
        errors = runner.aggregate_generation_metrics(scored, 10)["errors"]
        self.assertEqual(errors["metric_errors"], 6)
        self.assertEqual(errors["golden_ids"], ["g0", "g1"])

    def test_latency_and_long_answers(self) -> None:
        self.assertEqual(answer_length_fields("a b c", 2), {"answer_words": 3, "too_long": True})
        self.assertFalse(answer_length_fields("a b", 2)["too_long"])
        rows = [
            {"answer_length": 10, "ttft_ms": 100.0, "too_long": True},
            {"answer_length": 10, "ttft_ms": 300.0, "too_long": False},
            {"answer_length": 10, "ttft_ms": 5.0, "llm_skipped": True},
        ]
        summary = length_and_latency(rows)
        self.assertEqual(summary["p50_ttft_ms"], 200.0)
        self.assertAlmostEqual(summary["p95_ttft_ms"], 290.0)
        self.assertEqual(summary["long_answers"]["count"], 1)

    def _run(self, answers):
        records = [_record(golden_id=f"g{i}") for i in range(len(answers))]
        generation = self.generation.model_copy(update={"client": "openai_like", "reasoning_effort": "low"})
        with tempfile.TemporaryDirectory() as tmp, ExitStack() as stack:
            stack.enter_context(patch.object(results, "repo_root", return_value=Path(tmp)))
            stack.enter_context(patch.object(runner, "load_evals_config", return_value=self.config))
            stack.enter_context(patch.object(runner, "load_generation_config", return_value=generation))
            stack.enter_context(patch.object(runner, "load_goldens", return_value=records))
            stack.enter_context(patch.object(runner, "require_generation_runtime"))
            stack.enter_context(patch.object(runner, "get_embedder"))
            stack.enter_context(patch.object(runner, "build_judge", return_value=object()))
            stack.enter_context(patch.object(runner, "collect_answer", AsyncMock(side_effect=answers)))
            stack.enter_context(
                patch("evals.deepeval_adapter.build_generation_metric", side_effect=lambda *a, **k: StubMetric())
            )
            stack.enter_context(patch.object(runner, "setup_eval_logging", return_value=logging.getLogger("quiet")))
            stack.enter_context(patch("evals.run_log.get_eval_logger", return_value=logging.getLogger("quiet")))
            summary = asyncio.run(runner.run_generation_eval())
            directory = Path(summary["directory"])
            files = {path.name: path.read_text(encoding="utf-8") for path in directory.iterdir()}
        return summary, files

    def test_run_records_settings_and_survives_one_error(self) -> None:
        summary, files = self._run([_answer(), RuntimeError("boom"), _answer()])
        config = json.loads(files["config.json"])
        self.assertEqual(config["answer_reasoning_effort"], "low")
        self.assertIsNone(config["temperature"])
        self.assertEqual(config["refusal_text"], "I don't know.")
        self.assertEqual(config["thresholds"]["correctness"], 0.75)
        self.assertEqual(len(config["prompt_sha256"]), 64)
        self.assertIn("zerodha", config["tenant_policy_sha256"])
        for key in ("judge_reasoning_effort", "max_tokens", "embedding_model_id", "geval_correctness", "generation_eval"):
            self.assertIn(key, config)
        self.assertEqual(len(files["answers.jsonl"].splitlines()), 3)
        self.assertEqual(len(files["per_query.jsonl"].splitlines()), 3)
        metrics = summary["metrics"]
        self.assertEqual(metrics["errors"]["golden_ids"], ["g1"])
        self.assertIsNone(metrics["errors"]["stopped"])
        self.assertEqual(metrics["refusal"]["answerable"], 2)
        self.assertEqual(metrics["deepeval"]["correctness"]["failed"], 2)

    def test_run_stops_after_consecutive_answer_errors(self) -> None:
        summary, files = self._run([_answer(), RuntimeError("a"), RuntimeError("b"), _answer()])
        self.assertEqual(len(files["answers.jsonl"].splitlines()), 3)
        self.assertIn("answering", summary["metrics"]["errors"]["stopped"])
        self.assertEqual(summary["metrics"]["deepeval"], {})

    def test_missing_key_fails_before_answering(self) -> None:
        collect = AsyncMock()
        with patch.object(runner, "require_generation_runtime", side_effect=RuntimeError("no key")):
            with patch.object(runner, "collect_answer", collect), self.assertRaises(RuntimeError):
                asyncio.run(runner.run_generation_eval())
        collect.assert_not_called()


class GenerationCliWiringTests(unittest.TestCase):
    def test_cli_exits_nonzero_on_errors(self) -> None:
        summary = {"run_id": "r", "directory": None, "metrics": {"errors": {"count": 1}}}
        with patch.object(cli, "run_generation_eval", AsyncMock(return_value=summary)), patch.object(
            cli, "get_eval_logger", return_value=logging.getLogger("quiet")
        ):
            with self.assertRaises(SystemExit) as caught:
                cli.main(["--stage", "generation"])
        self.assertEqual(caught.exception.code, 1)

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
