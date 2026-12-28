"""CLI: python -m evals.run_eval --stage retrieval|generation|full."""
from __future__ import annotations

import argparse
import asyncio
import csv

from evals.bootstrap import ensure_import_paths, repo_root

ensure_import_paths()

from evals.generation.run_eval import run_generation_eval
from evals.golden_loader import load_goldens
from evals.retrieval.run_eval import run_retrieval_eval
from voicerag.core.config import load_evals_config, load_generation_config, load_retrieval_config


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run retrieval or generation evals from the CLI.")
    parser.add_argument("--stage", required=True, choices=["retrieval", "generation", "full"])
    parser.add_argument("--split", default=None, help="Override evals.yaml split")
    parser.add_argument("--limit", type=int, default=None, help="Score only the first N goldens")
    parser.add_argument(
        "--skip-deepeval",
        action="store_true",
        help="Retrieve and write operational metrics without calling the judge",
    )
    parser.add_argument(
        "--write-calibration",
        action="store_true",
        help="Write evals/golden/judge_calibration.csv for about 30 goldens after a retrieval run",
    )
    return parser


def write_calibration_sheet(limit: int = 30) -> None:
    """Write a new calibration sheet for owner spot-check. Does not edit golden labels."""
    records = load_goldens(split="dev")[:limit]
    path = repo_root() / "evals" / "golden" / "judge_calibration.csv"
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=["golden_id", "input", "expected_output", "owner_ok", "notes"],
        )
        writer.writeheader()
        for record in records:
            writer.writerow(
                {
                    "golden_id": record.golden_id,
                    "input": record.input,
                    "expected_output": record.expected_output or "",
                    "owner_ok": "",
                    "notes": "",
                }
            )
    print(f"wrote {path}")


async def _run_stage(args: argparse.Namespace) -> None:
    retrieval = load_retrieval_config()
    evals = load_evals_config()
    generation = load_generation_config()
    print(
        f"stage={args.stage} split={args.split or evals.split} top_k={retrieval.top_k} "
        f"judge={evals.judge.model_id} answer_model={generation.model_id} "
        f"deepeval={evals.deepeval_version} skip_deepeval={args.skip_deepeval}"
    )
    if args.stage in {"retrieval", "full"}:
        summary = await run_retrieval_eval(
            split=args.split,
            limit=args.limit,
            skip_deepeval=args.skip_deepeval,
        )
        print(f"retrieval_run_id={summary['run_id']} results={summary['directory']}")
        print(summary["metrics"])
    if args.stage in {"generation", "full"}:
        summary = await run_generation_eval(
            split=args.split,
            limit=args.limit,
            skip_deepeval=args.skip_deepeval,
        )
        print(f"generation_run_id={summary['run_id']} results={summary['directory']}")
        print(summary["metrics"])
    if args.write_calibration:
        write_calibration_sheet()


def main(argv: list[str] | None = None) -> None:
    args = build_parser().parse_args(argv)
    asyncio.run(_run_stage(args))


if __name__ == "__main__":
    main()
