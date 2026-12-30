"""Eval progress logging without running a live eval."""
import tempfile
import unittest
from pathlib import Path

from evals.bootstrap import ensure_import_paths

ensure_import_paths()

from evals.golden_loader import GoldenRecord
from evals.retrieval.run_eval import score_retrieved_rows
from voicerag.core.models import Chunk, RetrievalResult, ScoredChunk


def _record() -> GoldenRecord:
    return GoldenRecord(
        golden_id="g0003",
        tenant_id="zerodha",
        input="delivery brokerage",
        expected_output="Equity delivery is free.",
        answerable=True,
        split="dev",
    )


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


class EvalLoggingTests(unittest.TestCase):
    def test_setup_writes_timestamped_progress_to_run_log(self) -> None:
        from evals.run_log import setup_eval_logging

        with tempfile.TemporaryDirectory() as tmp:
            log_path = Path(tmp) / "run.log"
            logger = setup_eval_logging(log_path)
            logger.info("retrieve 1/77 golden_id=g0003 latency_ms=812")
            for handler in list(logger.handlers):
                handler.flush()
                handler.close()
                logger.removeHandler(handler)
            text = log_path.read_text(encoding="utf-8")
        self.assertIn("INFO", text)
        self.assertIn("retrieve 1/77 golden_id=g0003 latency_ms=812", text)
        self.assertRegex(text, r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}")

    def test_score_retrieved_rows_logs_query_progress(self) -> None:
        from evals.run_log import setup_eval_logging

        record = _record()
        rows = [
            {
                "golden_id": record.golden_id,
                "answerable": True,
                "split": "dev",
                "is_confident": True,
                "latency_ms": 12.0,
                "retrieval_context": ["Charges\nEquity delivery is free."],
                "result": _result(),
                "record": record,
            }
        ]
        setup_eval_logging()
        with self.assertLogs("evals", level="INFO") as captured:
            score_retrieved_rows(rows, config=type("Cfg", (), {"metrics": []})(), skip_deepeval=True)
        joined = "\n".join(captured.output)
        self.assertIn("score 1/1 golden_id=g0003", joined)
        self.assertIn("skip_deepeval=true", joined)


if __name__ == "__main__":
    unittest.main()
