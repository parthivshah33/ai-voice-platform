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
    parser.add_argument("--stage", required=True, choices=["retrieval", "generation", "full", "generator", "rag", "agent"])
    parser.add_argument("--contexts", help="Saved contexts for generator or full")
    parser.add_argument("--common-rules", action="store_true")
    parser.add_argument("--scenarios", action="store_true", help="Run the scripted calls only")
    parser.add_argument("--tenant", help="Scenario tenant")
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
    from evals.generation.stages import validate_snapshot
    from evals.golden_loader import select_goldens

    if args.scenarios:
        from evals.agent.scenarios import run_scenarios

        return await run_scenarios(args.tenant)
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
    if args.contexts:
        split = args.split or evals.split
        selection = select_goldens(load_goldens(evals, split=split), limit=args.limit,
                                   sample=args.sample, seed=args.seed)
        validate_snapshot(args.contexts, split, selection, evals)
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
    stages = ["generation"] if args.stage == "full" else [args.stage]
    if args.stage == "full" and args.contexts:
        stages.append("generator")
    for stage in stages:
        if stage == "retrieval":
            continue
        extra = {} if stage == "generation" else {
            "stage": stage, "contexts": args.contexts, "common_rules": args.common_rules,
        }
        summary = await run_generation_eval(
            **extra,
            split=args.split,
            limit=args.limit,
            sample=args.sample,
            seed=args.seed,
            skip_deepeval=args.skip_deepeval,
        )
        logger.info("generation_run_id=%s results=%s", summary["run_id"], summary["directory"])
        logger.info("generation_metrics=%s", summary["metrics"])
        if summary["metrics"]["errors"]["count"]:
            return 1
    if args.write_calibration:
        write_calibration_sheet()
    return 0


def main(argv: list[str] | None = None) -> None:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.stage == "generator" and not args.contexts:
        parser.error("generator requires --contexts")
    if args.contexts and args.stage not in {"generator", "full"}:
        parser.error("--contexts requires generator or full")
    if args.contexts and args.sample and args.seed is None:
        parser.error("Snapshot sampling needs an explicit seed")
    if args.common_rules and args.stage not in {"generator", "rag"}:
        parser.error("--common-rules requires rag or generator")
    if args.scenarios and (args.stage != "agent" or not args.tenant):
        parser.error("--scenarios requires --stage agent --tenant <id>")
    if args.tenant and not args.scenarios:
        parser.error("--tenant applies only to scenarios")
    code = asyncio.run(_run_stage(args))
    if code:
        raise SystemExit(code)


if __name__ == "__main__":
    main()
