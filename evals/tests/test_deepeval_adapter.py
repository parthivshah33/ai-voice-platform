"""DeepEval field mapping without calling the judge."""
import asyncio
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from evals.bootstrap import ensure_import_paths

ensure_import_paths()

from evals.deepeval_adapter import (
    build_generation_metric,
    build_metric,
    measure_generation_metrics,
    measure_metrics,
    metrics_for_record,
    test_case_fields,
)
from evals.golden_loader import GoldenRecord
from evals.metrics import aggregate_deepeval
from evals.openai_judge import CachedOpenAIJudge, split_metric_prompt
from voicerag.core.config import GEvalConfig, load_evals_config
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
        url="https://zerodha.com/charges",
        title="Charges",
        context="Charges",
        text="Equity delivery is free.",
        tokens=4,
        chunk_index=0,
    )
    return RetrievalResult(query="delivery brokerage", chunks=[ScoredChunk(chunk=chunk, score=0.9)], is_confident=True)


class FakeMetric:
    def __init__(self) -> None:
        self.score = 0.75
        self.reason = "stub"
        self.seen = None

    def measure(self, test_case) -> None:
        self.seen = test_case


class DeepEvalAdapterTests(unittest.TestCase):
    def test_maps_canonical_fields_and_retrieved_chunk_text(self) -> None:
        fields = test_case_fields(_record(), _result())
        self.assertEqual(fields["input"], "delivery brokerage")
        self.assertEqual(fields["expected_output"], "Equity delivery is free.")
        self.assertEqual(fields["retrieval_context"], ["Charges\nEquity delivery is free."])
        self.assertEqual(fields["actual_output"], "")

    def test_unanswerable_skips_recall_and_precision(self) -> None:
        names = metrics_for_record(
            _record(answerable=False, expected_output=None),
            ["contextual_recall", "contextual_precision", "contextual_relevancy"],
        )
        self.assertEqual(names, ["contextual_relevancy"])

    def test_measure_metrics_uses_injected_factory(self) -> None:
        created = {}

        def factory(name, judge):
            metric = FakeMetric()
            created[name] = metric
            return metric

        scores = measure_metrics(
            _record(),
            _result(),
            ["contextual_recall"],
            metric_factory=factory,
            test_case_factory=lambda fields: SimpleNamespace(**fields),
        )
        self.assertEqual(scores["contextual_recall"]["score"], 0.75)
        self.assertEqual(scores["contextual_recall"]["reason"], "stub")
        self.assertEqual(created["contextual_recall"].seen.input, "delivery brokerage")

    def test_measure_metrics_reuses_cached_metric_objects(self) -> None:
        created = []

        def factory(name, judge):
            metric = FakeMetric()
            created.append(metric)
            return metric

        cache = {}
        measure_metrics(
            _record(),
            _result(),
            ["contextual_recall"],
            metric_factory=factory,
            test_case_factory=lambda fields: SimpleNamespace(**fields),
            metric_cache=cache,
        )
        measure_metrics(
            _record(),
            _result(),
            ["contextual_recall"],
            metric_factory=factory,
            test_case_factory=lambda fields: SimpleNamespace(**fields),
            metric_cache=cache,
        )
        self.assertEqual(len(created), 1)

    def test_measure_metrics_omits_missing_reason(self) -> None:
        class ScoreOnlyMetric:
            def __init__(self) -> None:
                self.score = 0.5
                self.reason = None

            def measure(self, test_case) -> None:
                return None

        scores = measure_metrics(
            _record(),
            _result(),
            ["contextual_recall"],
            metric_factory=lambda name, judge: ScoreOnlyMetric(),
            test_case_factory=lambda fields: SimpleNamespace(**fields),
        )
        self.assertEqual(scores["contextual_recall"], {"score": 0.5})

    def test_threshold_adds_pass_result(self) -> None:
        for threshold, passed in ((0.75, True), (0.8, False)):
            scores = measure_metrics(
                _record(),
                _result(),
                ["contextual_recall"],
                thresholds={"contextual_recall": threshold},
                metric_factory=lambda name, judge: FakeMetric(),
                test_case_factory=lambda fields: SimpleNamespace(**fields),
            )
            self.assertEqual(scores["contextual_recall"]["threshold"], threshold)
            self.assertIs(scores["contextual_recall"]["passed"], passed)

    def test_aggregate_counts_passes_only_with_threshold(self) -> None:
        rows = [
            {"metrics": {"a": {"score": 1.0, "threshold": 0.5, "passed": True}, "b": {"score": 1.0}}},
            {"metrics": {"a": {"score": 0.0, "threshold": 0.5, "passed": False}, "b": {"score": None, "error": "x"}}},
        ]
        summary = aggregate_deepeval(rows, 10)
        self.assertEqual((summary["a"]["passed"], summary["a"]["failed"], summary["a"]["pass_rate"]), (1, 1, 0.5))
        self.assertEqual(set(summary["b"]), {"mean", "count", "bootstrap"})
        self.assertEqual(summary["b"]["count"], 1)


def _generation_scores(names, factory, **kwargs):
    return measure_generation_metrics(
        _record(),
        _result(),
        "Equity delivery is free.",
        names,
        metric_factory=factory,
        test_case_factory=lambda fields: SimpleNamespace(**fields),
        **kwargs,
    )


def _checked_metric(attribute: str) -> FakeMetric:
    metric = FakeMetric()
    setattr(metric, attribute, ["one", "two", "three"])
    metric.verdicts = [
        SimpleNamespace(verdict="yes", reason=None),
        SimpleNamespace(verdict="borderline", reason="unsupported"),
        SimpleNamespace(verdict="no", reason="wrong"),
    ]
    return metric


class GenerationScoringTests(unittest.TestCase):
    def test_failed_checks_follow_each_metrics_rule(self) -> None:
        metrics = {"faithfulness": _checked_metric("claims"), "answer_relevancy": _checked_metric("statements")}
        scores = _generation_scores(list(metrics), lambda name, judge: metrics[name])
        self.assertEqual(
            scores["faithfulness"]["failed_checks"],
            [
                {"text": "two", "verdict": "borderline", "reason": "unsupported"},
                {"text": "three", "verdict": "no", "reason": "wrong"},
            ],
        )
        self.assertEqual([c["text"] for c in scores["answer_relevancy"]["failed_checks"]], ["three"])
        lenient = _generation_scores(
            ["faithfulness"], lambda name, judge: metrics[name], penalize_ambiguous_claims=False
        )
        self.assertEqual([c["text"] for c in lenient["faithfulness"]["failed_checks"]], ["three"])

    def test_failed_metric_keeps_other_scores_and_leaves_cache(self) -> None:
        class Broken(FakeMetric):
            def measure(self, test_case) -> None:
                raise TimeoutError("slow")

        cache = {}
        with self.assertLogs("evals", level="ERROR"):
            scores = _generation_scores(
                ["faithfulness", "correctness"],
                lambda name, judge: Broken() if name == "faithfulness" else FakeMetric(),
                metric_cache=cache,
            )
        self.assertEqual(scores["faithfulness"], {"score": None, "error": "TimeoutError: slow"})
        self.assertEqual(scores["correctness"]["score"], 0.75)
        self.assertEqual(list(cache), ["correctness"])


class OfflineDeepEvalTests(unittest.TestCase):
    """Real DeepEval metrics with the network call replaced."""

    def setUp(self) -> None:
        self.judge = CachedOpenAIJudge(model="gpt-6-luna", api_key="test-key", temperature=1)
        self.prompts: list[str] = []
        self.rubric = GEvalConfig(
            evaluation_steps=["Compare the facts."],
            rubric=[{"score_range": [i, i], "expected_outcome": f"level {i}"} for i in range(5)],
        )

    async def _fake_generate(self, prompt, schema=None, audio=None):
        self.prompts.append(prompt)
        replies = {
            "ReasonScore": {"reason": "close", "score": 3},
            "Truths": {"truths": ["Delivery is free."]},
            "Claims": {"claims": ["Delivery is free.", "Delivery is instant."]},
            "Statements": {"statements": ["Delivery is free.", "The sky is blue."]},
        }
        name = schema.__name__
        if name == "Verdicts":
            second = "borderline" if "Claims:" in prompt else "no"
            return schema.model_validate({"verdicts": [{"verdict": "yes"}, {"verdict": second, "reason": "why"}]}), 0.0
        return schema.model_validate(replies[name]), 0.0

    def test_configured_rubric_loads_and_splits_at_test_case(self) -> None:
        from deepeval.test_case import LLMTestCase

        configured = load_evals_config().geval_correctness
        metric = build_generation_metric("correctness", self.judge, configured)
        self.assertEqual(len(metric.rubric), len(configured.rubric))
        case = LLMTestCase(**test_case_fields(_record(), _result(), actual_output="It is free."))
        prefix, suffix = split_metric_prompt(metric._results_prompt(case, False, None))
        self.assertIn("Rubric:", prefix)
        self.assertTrue(suffix.startswith("Test Case:"))

    def test_settings_reach_deepeval(self) -> None:
        metric = build_generation_metric("faithfulness", self.judge, threshold=0.9, penalize_ambiguous_claims=True)
        self.assertEqual(metric.threshold, 0.9)
        self.assertTrue(metric.penalize_ambiguous_claims)
        self.assertEqual(build_metric("contextual_recall", self.judge, 0.6).threshold, 0.6)

    def test_real_metrics_score_inside_event_loop(self) -> None:
        async def run():
            return measure_generation_metrics(
                _record(),
                _result(),
                "Delivery is free.",
                ["faithfulness", "answer_relevancy", "correctness"],
                judge=self.judge,
                correctness=self.rubric,
                thresholds={"correctness": 0.75},
            )

        with patch.object(self.judge, "a_generate", self._fake_generate):
            scores = asyncio.run(run())
        self.assertEqual(len(self.prompts), 6)
        self.assertEqual(scores["correctness"], {"score": 0.75, "reason": "close", "threshold": 0.75, "passed": True})
        self.assertEqual(
            scores["faithfulness"],
            {"score": 0.5, "failed_checks": [{"text": "Delivery is instant.", "verdict": "borderline", "reason": "why"}]},
        )
        self.assertEqual(scores["answer_relevancy"]["failed_checks"][0]["text"], "The sky is blue.")


class ImportBoundaryTests(unittest.TestCase):
    def test_voicerag_sources_do_not_import_deepeval(self) -> None:
        from pathlib import Path

        root = Path(__file__).resolve().parents[2] / "backend" / "src" / "voicerag"
        offenders = []
        for path in root.rglob("*.py"):
            text = path.read_text(encoding="utf-8")
            if "import deepeval" in text or "from deepeval" in text:
                offenders.append(str(path))
        self.assertEqual(offenders, [])


if __name__ == "__main__":
    unittest.main()
