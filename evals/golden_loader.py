"""Load golden rows through the evals.yaml column map."""
from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field

from evals.bootstrap import ensure_import_paths, repo_root

ensure_import_paths()

from voicerag.core.config import EvalsConfig, GoldenSourceConfig, load_evals_config
from voicerag.core.errors import ConfigError


class GoldenSchemaError(ConfigError):
    """Raised when a golden file is missing a mapped column."""


class GoldenStatement(BaseModel):
    """One grounded statement from a golden row."""

    text: str | None = None
    quote: str | None = None
    url: str | None = None


class GoldenRecord(BaseModel):
    """Canonical golden fields used by eval code."""

    golden_id: str
    tenant_id: str
    input: str
    expected_output: str | None = None
    answerable: bool
    split: str
    query_type: str | None = None
    style: str | None = None
    statements: list[GoldenStatement] = Field(default_factory=list)


def resolve_repo_path(path: str) -> Path:
    """Resolve a repo-relative or absolute path."""
    candidate = Path(path)
    if candidate.is_absolute():
        return candidate
    return repo_root() / candidate


def lookup_mapped(row: dict[str, Any], column: str, *, path: Path, canonical: str) -> Any:
    """Read a mapped column, including dotted nested paths."""
    current: Any = row
    for part in column.split("."):
        if not isinstance(current, dict) or part not in current:
            raise GoldenSchemaError(
                f"{path}: missing mapped column '{column}' for canonical field '{canonical}'"
            )
        current = current[part]
    return current


def _as_bool(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        lowered = value.strip().lower()
        if lowered in {"true", "1", "yes"}:
            return True
        if lowered in {"false", "0", "no", ""}:
            return False
    return bool(value)


def _as_statements(value: Any, source: GoldenSourceConfig, path: Path) -> list[GoldenStatement]:
    if value in (None, ""):
        return []
    if isinstance(value, str):
        value = json.loads(value)
    if not isinstance(value, list):
        raise GoldenSchemaError(f"{path}: mapped statements column must be a list")
    statements: list[GoldenStatement] = []
    mapping = source.statement_columns
    for item in value:
        if not isinstance(item, dict):
            raise GoldenSchemaError(f"{path}: each statement must be a mapping")
        statements.append(
            GoldenStatement(
                text=_optional_str(lookup_mapped(item, mapping.text, path=path, canonical="statements.text")),
                quote=_optional_str(lookup_mapped(item, mapping.quote, path=path, canonical="statements.quote")),
                url=_optional_str(lookup_mapped(item, mapping.url, path=path, canonical="statements.url")),
            )
        )
    return statements


def _optional_str(value: Any) -> str | None:
    if value is None:
        return None
    return str(value)


def read_golden_rows(path: Path, fmt: str) -> list[dict[str, Any]]:
    """Read jsonl, json, or csv golden rows."""
    if not path.exists():
        raise GoldenSchemaError(f"Missing golden file: {path}")
    if fmt == "jsonl":
        rows = []
        with path.open(encoding="utf-8") as handle:
            for line in handle:
                if line.strip():
                    rows.append(json.loads(line))
        return rows
    if fmt == "json":
        data = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(data, list):
            raise GoldenSchemaError(f"{path}: json golden file must be a list of objects")
        return data
    if fmt == "csv":
        with path.open(encoding="utf-8", newline="") as handle:
            return list(csv.DictReader(handle))
    raise GoldenSchemaError(f"Unsupported golden format: {fmt}")


def map_golden_row(row: dict[str, Any], source: GoldenSourceConfig, path: Path) -> GoldenRecord:
    """Map one file row onto the canonical GoldenRecord."""
    columns = source.columns
    expected = lookup_mapped(row, columns.expected_output, path=path, canonical="expected_output")
    return GoldenRecord(
        golden_id=str(lookup_mapped(row, columns.golden_id, path=path, canonical="golden_id")),
        tenant_id=str(lookup_mapped(row, columns.tenant_id, path=path, canonical="tenant_id")),
        input=str(lookup_mapped(row, columns.input, path=path, canonical="input")),
        expected_output=None if expected in (None, "") else str(expected),
        answerable=_as_bool(lookup_mapped(row, columns.answerable, path=path, canonical="answerable")),
        split=str(lookup_mapped(row, columns.split, path=path, canonical="split")),
        query_type=_optional_str(lookup_mapped(row, columns.query_type, path=path, canonical="query_type")),
        style=_optional_str(lookup_mapped(row, columns.style, path=path, canonical="style")),
        statements=_as_statements(
            lookup_mapped(row, columns.statements, path=path, canonical="statements"),
            source,
            path,
        ),
    )


def load_goldens(
    config: EvalsConfig | None = None,
    *,
    split: str | None = None,
    path: Path | None = None,
) -> list[GoldenRecord]:
    """Load goldens through the configured column map, optionally filtering by split."""
    evals = config or load_evals_config()
    source = evals.golden
    golden_path = path or resolve_repo_path(source.path)
    rows = read_golden_rows(golden_path, source.format)
    records = [map_golden_row(row, source, golden_path) for row in rows]
    wanted = split if split is not None else evals.split
    if wanted in {"", "all", "*"}:
        return records
    return [record for record in records if record.split == wanted]
