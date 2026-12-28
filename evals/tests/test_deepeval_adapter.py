"""DeepEval field mapping without calling the judge."""
import unittest
from types import SimpleNamespace

from evals.bootstrap import ensure_import_paths

ensure_import_paths()

from evals.deepeval_adapter import measure_metrics, metrics_for_record, test_case_fields
from evals.golden_loader import GoldenRecord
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
        self.assertEqual(created["contextual_recall"].seen.input, "delivery brokerage")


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
