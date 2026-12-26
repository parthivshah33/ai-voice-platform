"""Golden column-map loader."""
import json
import tempfile
import unittest
from pathlib import Path

from evals.bootstrap import ensure_import_paths

ensure_import_paths()

from evals.golden_loader import GoldenSchemaError, load_goldens, map_golden_row, read_golden_rows
from voicerag.core.config import load_evals_config


CURRENT_ROW = {
    "golden_id": "g0007",
    "tenant_id": "zerodha",
    "input": "delivery brokerage calculator zero",
    "expected_output": "Equity delivery is free.",
    "answerable": True,
    "statements": [{"text": "Equity delivery is free.", "quote": "absolutely free", "url": "https://zerodha.com/charges"}],
    "query_type": "factual_lookup",
    "style": "short_keyword",
    "split": "dev",
}


class GoldenLoaderTests(unittest.TestCase):
    def test_current_queries_jsonl_keys_load(self) -> None:
        records = load_goldens(split="all")
        self.assertEqual(len(records), 150)
        first = next(record for record in records if record.golden_id == "g0001")
        self.assertEqual(first.input, "which stock should I buy today?")
        self.assertFalse(first.answerable)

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

    def test_csv_rows_load_with_json_statements(self) -> None:
        config = load_evals_config()
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "goldens.csv"
            path.write_text(
                "golden_id,tenant_id,input,expected_output,answerable,split,query_type,style,statements\n"
                'g1,zerodha,hello,world,true,dev,factual_lookup,clean_written,"[{""text"":""world"",""quote"":""world"",""url"":""https://example.com""}]"\n',
                encoding="utf-8",
            )
            rows = read_golden_rows(path, "csv")
            record = map_golden_row(rows[0], config.golden, path)
        self.assertEqual(record.golden_id, "g1")
        self.assertTrue(record.answerable)
        self.assertEqual(record.statements[0].quote, "world")


if __name__ == "__main__":
    unittest.main()
