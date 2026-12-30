"""CLI: python -m evals.run_eval --stage retrieval|generation|full.

OpenAI billing and free daily caps (generation eval cost estimates): docs/owner-openai.md.
"""
from __future__ import annotations

import argparse
import asyncio
import csv

from evals.bootstrap import ensure_import_paths, repo_root

ensure_import_paths()

from evals.generation.run_eval import run_generation_eval
from evals.golden_loader import load_goldens
from evals.retrieval.run_eval import run_retrieval_eval
from evals.run_log import get_eval_logger, setup_eval_logging
from voicerag.core.config import load_evals_config, load_generation_config, load_retrieval_config


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run retrieval or generation evals from the CLI.")
    parser.add_argument("--stage", required=True, choices=["retrieval", "generation", "full"])
    parser.add_argument("--split", default=None, help="Override evals.yaml split")
    parser.add_argument("--limit", type=int, default=None, help="Score only the first N goldens")
    parser.add_argument("--sample", type=int, default=None, help="Score N random goldens from the split")
    parser.add_argument("--seed", type=int, default=None, help="RNG seed for --sample")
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
    get_eval_logger().info("wrote %s", path)


async def _run_stage(args: argparse.Namespace) -> int:
    setup_eval_logging()
    logger = get_eval_logger()
    retrieval = load_retrieval_config()
    evals = load_evals_config()
    generation = load_generation_config()
    logger.info(
        "stage=%s split=%s top_k=%s judge=%s/%s answer_model=%s/%s deepeval=%s skip_deepeval=%s",
        args.stage,
        args.split or evals.split,
        retrieval.top_k,
        evals.judge.provider,
        evals.judge.model_id,
        generation.provider,
        generation.model_id,
        evals.deepeval_version,
        args.skip_deepeval,
    )
    if args.stage in {"retrieval", "full"}:
        summary = await run_retrieval_eval(
            split=args.split,
            limit=args.limit,
            sample=args.sample,
            seed=args.seed,
            skip_deepeval=args.skip_deepeval,
        )
        logger.info("retrieval_run_id=%s results=%s", summary["run_id"], summary["directory"])
        logger.info("retrieval_metrics=%s", summary["metrics"])
    if args.stage in {"generation", "full"}:
        summary = await run_generation_eval(
            split=args.split,
            limit=args.limit,
            sample=args.sample,
            seed=args.seed,
            skip_deepeval=args.skip_deepeval,
        )
        logger.info("generation_run_id=%s results=%s", summary["run_id"], summary["directory"])
        logger.info("generation_metrics=%s", summary["metrics"])
    if args.write_calibration:
        write_calibration_sheet()
    if args.stage in {"generation", "full"} and summary["metrics"]["errors"]["count"]:
        return 1
    return 0


def main(argv: list[str] | None = None) -> None:
    args = build_parser().parse_args(argv)
    code = asyncio.run(_run_stage(args))
    if code:
        raise SystemExit(code)


if __name__ == "__main__":
    main()
