"""Run parked generation evals. Do not invoke until the owner asks."""
from __future__ import annotations

import time
from typing import Any

from evals.bootstrap import ensure_import_paths

ensure_import_paths()

from evals.deepeval_adapter import (
    generation_metrics_for_record,
    measure_generation_metrics,
    retrieval_context_from_result,
)
from evals.generation.metrics import is_refusal, length_and_latency, refusal_rates
from evals.golden_loader import GoldenRecord, load_goldens
from evals.metrics import bootstrap_mean_ci, latency_summary
from evals.results import new_run_id, write_run_bundle
from voicerag.core.config import load_embedding_config, load_evals_config, load_generation_config, load_retrieval_config
from voicerag.generation.reply import reply
from voicerag.generation.speakable import speakable_text


async def collect_answer(tenant_id: str, query: str) -> dict[str, Any]:
    """Retrieve, stream an answer, and record length plus time to first token."""
    started = time.perf_counter()
    result, tokens = await reply(tenant_id, query, [])
    first_token_at = None
    chunks: list[str] = []
    async for chunk in tokens:
        if first_token_at is None:
            first_token_at = time.perf_counter()
        chunks.append(chunk)
    finished = time.perf_counter()
    answer = speakable_text("".join(chunks))
    ttft_ms = None if first_token_at is None else (first_token_at - started) * 1000.0
    return {
        "result": result,
        "answer": answer,
        "llm_skipped": not result.is_confident,
        "answer_length": len(answer),
        "ttft_ms": ttft_ms,
        "latency_ms": (finished - started) * 1000.0,
        "retrieval_context": retrieval_context_from_result(result),
    }


def score_generation_rows(
    rows: list[dict[str, Any]],
    config,
    generation,
    *,
    skip_deepeval: bool = False,
    judge=None,
    metric_factory=None,
    test_case_factory=None,
) -> list[dict[str, Any]]:
    """Attach DeepEval and refusal fields to generated rows."""
    scored: list[dict[str, Any]] = []
    active_judge = judge
    if not skip_deepeval and active_judge is None and metric_factory is None:
        from evals.deepeval_adapter import build_judge

        active_judge = build_judge(config)
    for row in rows:
        record: GoldenRecord = row["record"]
        refused = is_refusal(
            row["answer"],
            refusal_text=generation.refusal_text,
            llm_skipped=row["llm_skipped"],
        )
        metric_names = [] if skip_deepeval else generation_metrics_for_record(record, config.generation_metrics)
        metric_scores = {}
        if metric_names:
            metric_scores = measure_generation_metrics(
                record,
                row["result"],
                row["answer"],
                metric_names,
                judge=active_judge,
                criteria=config.geval_correctness_criteria,
                metric_factory=metric_factory,
                test_case_factory=test_case_factory,
            )
        scored.append(
            {
                "golden_id": row["golden_id"],
                "answerable": row["answerable"],
                "split": row["split"],
                "is_confident": row["result"].is_confident,
                "refused": refused,
                "answer": row["answer"],
                "answer_length": row["answer_length"],
                "ttft_ms": row["ttft_ms"],
                "latency_ms": row["latency_ms"],
                "retrieval_context": row["retrieval_context"],
                "metrics": metric_scores,
            }
        )
    return scored


def aggregate_generation_metrics(per_query: list[dict[str, Any]], bootstrap_samples: int) -> dict[str, Any]:
    """Aggregate DeepEval means, refusal rates, length, and latency."""
    metric_values: dict[str, list[float]] = {}
    for row in per_query:
        for name, payload in row["metrics"].items():
            if payload.get("score") is None:
                continue
            metric_values.setdefault(name, []).append(float(payload["score"]))
    deepeval = {}
    for name, values in metric_values.items():
        deepeval[name] = {
            "mean": (sum(values) / len(values)) if values else None,
            "count": len(values),
            "bootstrap": bootstrap_mean_ci(values, bootstrap_samples),
        }
    return {
        "deepeval": deepeval,
        "refusal": refusal_rates(per_query),
        "length_latency": length_and_latency(per_query),
        "latency": latency_summary([row["latency_ms"] for row in per_query]),
        "queries": len(per_query),
    }


async def run_generation_eval(
    *,
    split: str | None = None,
    limit: int | None = None,
    skip_deepeval: bool = False,
    write_bundle: bool = True,
) -> dict[str, Any]:
    """Run generation evals and optionally write evals/results/<run_id>/."""
    evals = load_evals_config()
    retrieval = load_retrieval_config()
    generation = load_generation_config()
    embedding = load_embedding_config()
    records = load_goldens(evals, split=split or evals.split)
    if limit is not None:
        records = records[:limit]
    generated = []
    for record in records:
        payload = await collect_answer(record.tenant_id, record.input)
        payload.update(
            {
                "golden_id": record.golden_id,
                "answerable": record.answerable,
                "split": record.split,
                "record": record,
            }
        )
        generated.append(payload)
    per_query = score_generation_rows(
        generated,
        evals,
        generation,
        skip_deepeval=skip_deepeval,
    )
    metrics = aggregate_generation_metrics(per_query, evals.bootstrap_samples)
    run_id = new_run_id("generation")
    config_payload = {
        "run_id": run_id,
        "stage": "generation",
        "split": split or evals.split,
        "embedding_provider": embedding.provider,
        "collection": embedding.collection_name,
        "top_k": retrieval.top_k,
        "confidence_threshold": retrieval.confidence_threshold,
        "answer_provider": generation.provider,
        "answer_model_id": generation.model_id,
        "judge_model_id": evals.judge.model_id,
        "deepeval_version": evals.deepeval_version,
        "metrics": evals.generation_metrics,
        "skip_deepeval": skip_deepeval,
        "golden_path": evals.golden.path,
    }
    directory = None
    if write_bundle:
        directory = str(write_run_bundle(run_id, config_payload, metrics, per_query))
    return {"run_id": run_id, "directory": directory, "metrics": metrics, "config": config_payload}
