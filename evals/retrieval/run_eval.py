"""Run retrieval evals for one split and write a result bundle."""
from __future__ import annotations

import asyncio
import time
from typing import Any

from evals.bootstrap import ensure_import_paths

ensure_import_paths()

from evals.deepeval_adapter import judge_usage_totals, measure_metrics, metrics_for_record, retrieval_context_from_result
from evals.golden_loader import GoldenRecord, load_goldens, select_goldens
from evals.metrics import aggregate_deepeval, confidence_rates, latency_summary
from evals.results import new_run_id, run_dir, write_run_bundle
from evals.run_log import get_eval_logger, log_judge_usage, log_progress, setup_eval_logging
from voicerag.core.config import load_embedding_config, load_evals_config, load_retrieval_config
from voicerag.retrieval.retrieve import retrieve


async def evaluate_record(record: GoldenRecord, retrieval_config) -> dict[str, Any]:
    """Retrieve once for a golden and capture latency."""
    started = time.perf_counter()
    result = await retrieve(record.tenant_id, record.input, config=retrieval_config)
    latency_ms = (time.perf_counter() - started) * 1000.0
    return {
        "golden_id": record.golden_id,
        "answerable": record.answerable,
        "split": record.split,
        "is_confident": result.is_confident,
        "latency_ms": latency_ms,
        "retrieval_context": retrieval_context_from_result(result),
        "result": result,
        "record": record,
    }


def score_retrieved_rows(
    rows: list[dict[str, Any]],
    config,
    *,
    skip_deepeval: bool = False,
    judge=None,
    metric_factory=None,
    test_case_factory=None,
) -> list[dict[str, Any]]:
    """Attach DeepEval scores to retrieved rows."""
    scored: list[dict[str, Any]] = []
    active_judge = judge
    metric_cache: dict[str, Any] = {}
    if not skip_deepeval and active_judge is None and metric_factory is None:
        from evals.deepeval_adapter import build_judge

        active_judge = build_judge(config)
    total = len(rows)
    for index, row in enumerate(rows, start=1):
        record: GoldenRecord = row["record"]
        metric_names = [] if skip_deepeval else metrics_for_record(record, config.metrics)
        metric_scores = {}
        if metric_names:
            try:
                metric_scores = measure_metrics(
                    record,
                    row["result"],
                    metric_names,
                    judge=active_judge,
                    thresholds=config.thresholds,
                    metric_factory=metric_factory,
                    test_case_factory=test_case_factory,
                    metric_cache=metric_cache,
                )
            except Exception:
                get_eval_logger().exception(
                    "score failed %s/%s golden_id=%s",
                    index,
                    total,
                    record.golden_id,
                )
                raise
        log_progress(
            "score",
            index,
            total,
            record.golden_id,
            metrics=",".join(metric_names) or "none",
            skip_deepeval=skip_deepeval,
        )
        if active_judge is not None:
            log_judge_usage(active_judge)
        scored.append(
            {
                "golden_id": row["golden_id"],
                "answerable": row["answerable"],
                "split": row["split"],
                "is_confident": row["is_confident"],
                "latency_ms": row["latency_ms"],
                "retrieval_context": row["retrieval_context"],
                "metrics": metric_scores,
            }
        )
    return scored


def aggregate_metrics(per_query: list[dict[str, Any]], bootstrap_samples: int) -> dict[str, Any]:
    """Aggregate DeepEval means, bootstrap CIs, confidence rates, and latency."""
    return {
        "deepeval": aggregate_deepeval(per_query, bootstrap_samples),
        "confidence": confidence_rates(per_query),
        "latency": latency_summary([row["latency_ms"] for row in per_query]),
        "queries": len(per_query),
    }


async def run_retrieval_eval(
    *,
    split: str | None = None,
    limit: int | None = None,
    sample: int | None = None,
    seed: int | None = None,
    skip_deepeval: bool = False,
    write_bundle: bool = True,
) -> dict[str, Any]:
    """Run retrieval evals and optionally write evals/results/<run_id>/."""
    evals = load_evals_config()
    retrieval = load_retrieval_config()
    embedding = load_embedding_config()
    records = select_goldens(
        load_goldens(evals, split=split or evals.split),
        limit=limit,
        sample=sample,
        seed=seed,
    )
    run_id = new_run_id("retrieval")
    setup_eval_logging(run_dir(run_id) / "run.log")
    logger = get_eval_logger()
    logger.info(
        "retrieval start queries=%s split=%s top_k=%s skip_deepeval=%s sample=%s seed=%s ids=%s",
        len(records),
        split or evals.split,
        retrieval.top_k,
        skip_deepeval,
        sample,
        seed,
        ",".join(record.golden_id for record in records),
    )
    retrieved = []
    total = len(records)
    for index, record in enumerate(records, start=1):
        try:
            row = await evaluate_record(record, retrieval)
        except Exception:
            logger.exception("retrieve failed %s/%s golden_id=%s", index, total, record.golden_id)
            raise
        log_progress(
            "retrieve",
            index,
            total,
            record.golden_id,
            latency_ms=row["latency_ms"],
            hits=len(row["result"].chunks),
            confident=row["is_confident"],
        )
        retrieved.append(row)
    judge = None
    if not skip_deepeval:
        from evals.deepeval_adapter import build_judge

        judge = build_judge(evals)
        logger.info("judge ready provider=%s model=%s", evals.judge.provider, evals.judge.model_id)
    per_query = score_retrieved_rows(retrieved, evals, skip_deepeval=skip_deepeval, judge=judge)
    metrics = aggregate_metrics(per_query, evals.bootstrap_samples)
    usage = judge_usage_totals(judge)
    if usage is not None:
        metrics["judge_usage"] = usage
        log_judge_usage(judge)
    config_payload = {
        "run_id": run_id,
        "stage": "retrieval",
        "split": split or evals.split,
        "embedding_provider": embedding.provider,
        "embedding_model_id": embedding.model_id,
        "collection": embedding.collection_name,
        "top_k": retrieval.top_k,
        "confidence_threshold": retrieval.confidence_threshold,
        "judge_provider": evals.judge.provider,
        "judge_model_id": evals.judge.model_id,
        "gemini_requests_per_minute": evals.gemini_requests_per_minute,
        "deepeval_version": evals.deepeval_version,
        "metrics": evals.metrics,
        "thresholds": {name: evals.thresholds.get(name) for name in evals.metrics},
        "skip_deepeval": skip_deepeval,
        "limit": limit,
        "sample": sample,
        "seed": seed,
        "golden_ids": [record.golden_id for record in records],
        "golden_path": evals.golden.path,
        "golden_columns": evals.golden.columns.model_dump(),
    }
    directory = None
    if write_bundle:
        directory = str(write_run_bundle(run_id, config_payload, metrics, per_query))
        logger.info("retrieval done run_id=%s results=%s", run_id, directory)
    else:
        logger.info("retrieval done run_id=%s results=none", run_id)
    return {"run_id": run_id, "directory": directory, "metrics": metrics, "config": config_payload}
