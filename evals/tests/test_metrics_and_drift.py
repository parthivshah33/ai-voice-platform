"""Confidence rates, latency, bootstrap, and quote drift helpers."""
import unittest

from evals.bootstrap import ensure_import_paths

ensure_import_paths()

from evals.golden_loader import GoldenRecord, GoldenStatement
from evals.metrics import bootstrap_mean_ci, confidence_rates, latency_summary
from evals.retrieval.check_drift import check_golden_drift, quote_in_page


class MetricsTests(unittest.TestCase):
    def test_confidence_rates_use_mapped_answerable(self) -> None:
        rows = [
            {"answerable": True, "is_confident": True},
            {"answerable": True, "is_confident": False},
            {"answerable": False, "is_confident": True},
            {"answerable": False, "is_confident": False},
        ]
        rates = confidence_rates(rows)
        self.assertEqual(rates["false_refusal"], 1)
        self.assertEqual(rates["false_confident"], 1)
        self.assertEqual(rates["false_refusal_rate"], 0.5)
        self.assertEqual(rates["false_confident_rate"], 0.5)

    def test_latency_summary_reports_p50_and_p95(self) -> None:
        summary = latency_summary([10.0, 20.0, 30.0, 40.0, 50.0])
        self.assertEqual(summary["p50_ms"], 30.0)
        self.assertGreater(summary["p95_ms"], summary["p50_ms"])

    def test_bootstrap_ci_is_stable_for_constant_scores(self) -> None:
        interval = bootstrap_mean_ci([0.8, 0.8, 0.8], samples=50, seed=1)
        self.assertAlmostEqual(interval["mean"], 0.8)
        self.assertAlmostEqual(interval["low"], 0.8)
        self.assertAlmostEqual(interval["high"], 0.8)


class DriftTests(unittest.TestCase):
    def test_quote_match_ignores_whitespace(self) -> None:
        self.assertTrue(quote_in_page("hello   world", "xx hello world yy"))

    def test_missing_quote_is_reported(self) -> None:
        record = GoldenRecord(
            golden_id="g1",
            tenant_id="zerodha",
            input="q",
            expected_output="a",
            answerable=True,
            split="dev",
            statements=[GoldenStatement(text="a", quote="not on page", url="https://example.com/a")],
        )
        findings = check_golden_drift([record], {"https://example.com/a": "other text"})
        self.assertEqual(findings[0]["status"], "missing_quote")


if __name__ == "__main__":
    unittest.main()
