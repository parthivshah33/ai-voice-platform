"""Golden column-map loader."""
import tempfile
import unittest
from pathlib import Path

from evals.bootstrap import ensure_import_paths

ensure_import_paths()

from evals.golden_loader import GoldenSchemaError, load_goldens, map_golden_row, read_golden_rows, select_goldens
from voicerag.core.config import load_evals_config
from voicerag.core.errors import ConfigError


CURRENT_ROW = {
    "golden_id": "g0007",
    "tenant_id": "zerodha",
    "input": "delivery brokerage calculator zero",
    "expected_output": "Equity delivery is free.",
    "answerable": True,
    "split": "dev",
}

KEPT_FIELDS = {"golden_id", "tenant_id", "input", "expected_output", "answerable", "split"}


class GoldenLoaderTests(unittest.TestCase):
    def test_current_queries_jsonl_keys_load(self) -> None:
        records = load_goldens(split="all")
        self.assertEqual(len(records), 100)
        first = next(record for record in records if record.golden_id == "g0001")
        self.assertEqual(first.input, "which stock should I buy today?")
        self.assertFalse(first.answerable)
        self.assertEqual(set(records[0].model_dump()), KEPT_FIELDS)
        dropped = {"g0009", "g0010", "g0138"}
        loaded_ids = {record.golden_id for record in records}
        self.assertTrue(dropped.isdisjoint(loaded_ids))

    def test_renamed_query_column_loads_after_yaml_map_change(self) -> None:
        config = load_evals_config()
        renamed = config.golden.model_copy(
            update={"columns": config.golden.columns.model_copy(update={"input": "query"})}
        )
        row = dict(CURRENT_ROW)
        row["query"] = row.pop("input")
        record = map_golden_row(row, renamed, Path("fixture.jsonl"))
        self.assertEqual(record.input, "delivery brokerage calculator zero")

    def test_missing_mapped_column_names_file_and_both_keys(self) -> None:
        config = load_evals_config()
        row = dict(CURRENT_ROW)
        del row["input"]
        with self.assertRaises(GoldenSchemaError) as raised:
            map_golden_row(row, config.golden, Path("evals/golden/queries.jsonl"))
        message = str(raised.exception)
        self.assertIn("queries.jsonl", message)
        self.assertIn("input", message)

    def test_csv_rows_load_six_columns(self) -> None:
        config = load_evals_config()
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "goldens.csv"
            path.write_text(
                "golden_id,tenant_id,input,expected_output,answerable,split\n"
                "g1,zerodha,hello,world,true,dev\n",
                encoding="utf-8",
            )
            rows = read_golden_rows(path, "csv")
            record = map_golden_row(rows[0], config.golden, path)
        self.assertEqual(record.golden_id, "g1")
        self.assertTrue(record.answerable)
        self.assertEqual(record.expected_output, "world")
        self.assertEqual(set(record.model_dump()), KEPT_FIELDS)

    def test_select_goldens_sample_is_reproducible_with_seed(self) -> None:
        records = load_goldens(split="all")
        first = select_goldens(records, sample=5, seed=7)
        second = select_goldens(records, sample=5, seed=7)
        self.assertEqual(len(first), 5)
        self.assertEqual([row.golden_id for row in first], [row.golden_id for row in second])
        with self.assertRaises(ConfigError):
            select_goldens(records, limit=5, sample=5)


if __name__ == "__main__":
    unittest.main()
