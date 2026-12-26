"""Run retrieval evals for one split and write a result bundle."""
from __future__ import annotations

import asyncio
import time
from typing import Any

from evals.bootstrap import ensure_import_paths

ensure_import_paths()

from evals.deepeval_adapter import measure_metrics, metrics_for_record, retrieval_context_from_result
from evals.golden_loader import GoldenRecord, load_goldens
from evals.metrics import bootstrap_mean_ci, confidence_rates, latency_summary
from evals.results import new_run_id, write_run_bundle
from voicerag.core.config import load_embedding_config, load_evals_config, load_retrieval_config
from voicerag.retrieval.retrieve import retrieve


def _mean(values: list[float]) -> float | None:
    if not values:
        return None
    return sum(values) / len(values)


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
    if not skip_deepeval and active_judge is None and metric_factory is None:
        from evals.deepeval_adapter import build_judge

        active_judge = build_judge(config)
    for row in rows:
        record: GoldenRecord = row["record"]
        metric_names = [] if skip_deepeval else metrics_for_record(record, config.metrics)
        metric_scores = {}
        if metric_names:
            metric_scores = measure_metrics(
                record,
                row["result"],
                metric_names,
                judge=active_judge,
                metric_factory=metric_factory,
                test_case_factory=test_case_factory,
            )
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
    metric_values: dict[str, list[float]] = {}
    for row in per_query:
        for name, payload in row["metrics"].items():
            if payload.get("score") is None:
                continue
            metric_values.setdefault(name, []).append(float(payload["score"]))
    deepeval = {}
    for name, values in metric_values.items():
        deepeval[name] = {
            "mean": _mean(values),
            "count": len(values),
            "bootstrap": bootstrap_mean_ci(values, bootstrap_samples),
        }
    return {
        "deepeval": deepeval,
        "confidence": confidence_rates(per_query),
        "latency": latency_summary([row["latency_ms"] for row in per_query]),
        "queries": len(per_query),
    }


async def run_retrieval_eval(
    *,
    split: str | None = None,
    limit: int | None = None,
    skip_deepeval: bool = False,
    write_bundle: bool = True,
) -> dict[str, Any]:
    """Run retrieval evals and optionally write evals/results/<run_id>/."""
    evals = load_evals_config()
    retrieval = load_retrieval_config()
    embedding = load_embedding_config()
    records = load_goldens(evals, split=split or evals.split)
    if limit is not None:
        records = records[:limit]
    retrieved = [await evaluate_record(record, retrieval) for record in records]
    per_query = score_retrieved_rows(retrieved, evals, skip_deepeval=skip_deepeval)
    metrics = aggregate_metrics(per_query, evals.bootstrap_samples)
    run_id = new_run_id("retrieval")
    config_payload = {
        "run_id": run_id,
        "stage": "retrieval",
        "split": split or evals.split,
        "embedding_provider": embedding.provider,
        "collection": embedding.collection_name,
        "top_k": retrieval.top_k,
        "confidence_threshold": retrieval.confidence_threshold,
        "judge_model_id": evals.judge.model_id,
        "deepeval_version": evals.deepeval_version,
        "metrics": evals.metrics,
        "skip_deepeval": skip_deepeval,
        "golden_path": evals.golden.path,
        "golden_columns": evals.golden.columns.model_dump(),
    }
    directory = None
    if write_bundle:
        directory = str(write_run_bundle(run_id, config_payload, metrics, per_query))
    return {"run_id": run_id, "directory": directory, "metrics": metrics, "config": config_payload}
