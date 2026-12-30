"""Write one eval run bundle under evals/results/<run_id>/."""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from evals.bootstrap import repo_root


def new_run_id(stage: str) -> str:
    """Return a timestamped run id."""
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    return f"{stage}-{stamp}"


def run_dir(run_id: str) -> Path:
    """Return evals/results/<run_id>."""
    path = repo_root() / "evals" / "results" / run_id
    path.mkdir(parents=True, exist_ok=True)
    return path


def write_json(path: Path, payload: dict) -> None:
    """Write one JSON object."""
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def write_jsonl(path: Path, rows: list[dict]) -> None:
    """Write JSONL rows."""
    with path.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")


def append_jsonl(path: Path, row: dict) -> None:
    """Append one JSONL row and close the file so it survives an interruption."""
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(row, ensure_ascii=False) + "\n")


def write_run_bundle(run_id: str, config: dict, metrics: dict, per_query: list[dict]) -> Path:
    """Write config.json, metrics.json, and per_query.jsonl for one run."""
    directory = run_dir(run_id)
    write_json(directory / "config.json", config)
    write_json(directory / "metrics.json", metrics)
    write_jsonl(directory / "per_query.jsonl", per_query)
    return directory
