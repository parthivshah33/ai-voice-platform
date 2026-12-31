"""Run parked generation evals. Do not invoke until the owner asks."""
from __future__ import annotations

import hashlib
import time
from pathlib import Path
from typing import Any

from evals.bootstrap import ensure_import_paths

ensure_import_paths()

from evals.deepeval_adapter import (
    build_judge,
    error_text,
    generation_metrics_for_record,
    judge_usage_totals,
    measure_generation_metrics,
    refusal_scores,
    retrieval_context_from_result,
)
from evals.generation.metrics import answer_length_fields, is_refusal, length_and_latency, refusal_rates
from evals.golden_loader import GoldenRecord, load_goldens, select_goldens
from evals.metrics import aggregate_deepeval, latency_summary
from evals.results import append_jsonl, new_run_id, run_dir, write_json, write_run_bundle
from evals.run_log import log_judge_usage, log_progress, setup_eval_logging
from voicerag.core.config import (
    load_embedding_config,
    load_evals_config,
    load_generation_config,
    load_retrieval_config,
    load_tenant_config,
    require_generation_runtime,
)
from voicerag.generation.prompts import SHARED_SYSTEM_TEMPLATE
from voicerag.generation.reply import reply
from voicerag.generation.speakable import speakable_text
from voicerag.infra.embedder import get_embedder


class ErrorStreak:
    """Track consecutive failed questions and decide when to stop."""

    def __init__(self, limit: int) -> None:
        self.limit = limit
        self.count = 0

    @property
    def stopped(self) -> bool:
        return self.count >= self.limit

    def record(self, failed: bool) -> bool:
        self.count = self.count + 1 if failed else 0
        return self.stopped


def _sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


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


def _question_fields(record: GoldenRecord) -> dict[str, Any]:
    return {
        "golden_id": record.golden_id,
        "answerable": record.answerable,
        "split": record.split,
        "input": record.input,
        "expected_output": record.expected_output,
    }


def _answer_fields(row: dict[str, Any]) -> dict[str, Any]:
    fields = _question_fields(row["record"])
    if "error" in row:
        return {**fields, "error": row["error"]}
    return {
        **fields,
        **row.get("details", {}),
        "is_confident": row["result"].is_confident if row["result"] is not None else None,
        "llm_skipped": row["llm_skipped"],
        "answer": row["answer"],
        "answer_length": row["answer_length"],
        "ttft_ms": row["ttft_ms"],
        "latency_ms": row["latency_ms"],
        "retrieval_context": row["retrieval_context"],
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
    output_path: Path | None = None,
    streak: ErrorStreak | None = None,
) -> list[dict[str, Any]]:
    """Attach DeepEval and refusal fields to generated rows.

    Scoring stops early after too many consecutive questions with a failed metric,
    so the returned list can be shorter than `rows`.
    """
    scored: list[dict[str, Any]] = []
    active_judge = judge
    metric_cache: dict[str, Any] = {}
    settings = config.generation_eval
    streak = streak or ErrorStreak(settings.max_consecutive_errors)
    if not skip_deepeval and active_judge is None and metric_factory is None:
        active_judge = build_judge(config)
    total = len(rows)
    for index, row in enumerate(rows, start=1):
        record: GoldenRecord = row["record"]
        stop = False
        if "error" in row:
            entry = {**_answer_fields(row), "metrics": {}}
        else:
            details = row.get("details", {})
            refused = details["outcome"] in {"refused", "declined", "blocked", "invalid"} if details else is_refusal(
                row["answer"],
                refusal_text=generation.refusal_text,
                llm_skipped=row["llm_skipped"],
            )
            metric_names = [] if skip_deepeval else generation_metrics_for_record(record, config.generation_metrics)
            metric_scores: dict[str, dict[str, Any]] = {}
            if row["result"] is None and not refused:
                metric_names = []
            if metric_names and refused:
                metric_scores = refusal_scores(metric_names, config.thresholds)
                metric_names = []
            elif metric_names:
                metric_scores = measure_generation_metrics(
                    record,
                    row["result"],
                    row["answer"],
                    metric_names,
                    judge=active_judge,
                    correctness=config.geval_correctness,
                    thresholds=config.thresholds,
                    penalize_ambiguous_claims=settings.penalize_ambiguous_claims,
                    metric_factory=metric_factory,
                    test_case_factory=test_case_factory,
                    metric_cache=metric_cache,
                )
                stop = streak.record(any("error" in payload for payload in metric_scores.values()))
            log_progress(
                "score",
                index,
                total,
                record.golden_id,
                metrics=",".join(metric_names) or "none",
                refused=refused,
                skip_deepeval=skip_deepeval,
            )
            if active_judge is not None:
                log_judge_usage(active_judge)
            entry = {
                **_answer_fields(row),
                "refused": refused,
                **answer_length_fields(row["answer"], settings.max_answer_words),
                "metrics": metric_scores,
            }
        scored.append(entry)
        if output_path is not None:
            append_jsonl(output_path, entry)
        if stop:
            break
    return scored


def error_summary(per_query: list[dict[str, Any]], stopped: str | None = None) -> dict[str, Any]:
    """Count failed answers and failed metric calls."""
    answer_errors = 0
    metric_errors = 0
    golden_ids = []
    for row in per_query:
        failed_answer = "error" in row
        failed_metrics = sum(1 for payload in row["metrics"].values() if "error" in payload)
        answer_errors += int(failed_answer)
        metric_errors += failed_metrics
        if failed_answer or failed_metrics:
            golden_ids.append(row["golden_id"])
    return {
        "count": answer_errors + metric_errors,
        "answer_errors": answer_errors,
        "metric_errors": metric_errors,
        "golden_ids": golden_ids,
        "stopped": stopped,
    }


def aggregate_generation_metrics(
    per_query: list[dict[str, Any]], bootstrap_samples: int, stopped: str | None = None
) -> dict[str, Any]:
    """Aggregate DeepEval means, refusal rates, length, and latency."""
    answered = [row for row in per_query if "error" not in row]
    return {
        "deepeval": aggregate_deepeval(answered, bootstrap_samples),
        "refusal": refusal_rates(answered),
        "length_latency": length_and_latency(answered),
        "latency": latency_summary([row["latency_ms"] for row in answered]),
        "queries": len(per_query),
        "errors": error_summary(per_query, stopped),
    }


def _config_payload(run_id, evals, retrieval, generation, embedding, records) -> dict[str, Any]:
    temperature_unused = bool(generation.reasoning_effort) and generation.client != "gemini"
    tenant_ids = sorted({record.tenant_id for record in records})
    return {
        "run_id": run_id,
        "stage": "generation",
        "embedding_provider": embedding.provider,
        "embedding_model_id": embedding.model_id,
        "collection": embedding.collection_name,
        "top_k": retrieval.top_k,
        "confidence_threshold": retrieval.confidence_threshold,
        "answer_provider": generation.provider,
        "answer_model_id": generation.model_id,
        "answer_reasoning_effort": generation.reasoning_effort,
        "temperature": None if temperature_unused else generation.temperature,
        "max_tokens": generation.max_tokens,
        "refusal_text": generation.refusal_text,
        "prompt_sha256": _sha256(SHARED_SYSTEM_TEMPLATE),
        "tenant_policy_sha256": {
            tenant_id: _sha256("\n".join(load_tenant_config(tenant_id).policy_lines)) for tenant_id in tenant_ids
        },
        "judge_provider": evals.judge.provider,
        "judge_model_id": evals.judge.model_id,
        "judge_reasoning_effort": evals.judge.reasoning_effort,
        "deepeval_version": evals.deepeval_version,
        "metrics": evals.generation_metrics,
        "thresholds": {name: evals.thresholds.get(name) for name in evals.generation_metrics},
        "geval_correctness": evals.geval_correctness.model_dump(mode="json") if evals.geval_correctness else None,
        "generation_eval": evals.generation_eval.model_dump(),
        "golden_ids": [record.golden_id for record in records],
        "golden_path": evals.golden.path,
    }


async def run_generation_eval(
    *,
    split: str | None = None,
    limit: int | None = None,
    sample: int | None = None,
    seed: int | None = None,
    skip_deepeval: bool = False,
    write_bundle: bool = True,
    stage: str = "generation",
    contexts=None,
    common_rules: bool = False,
) -> dict[str, Any]:
    """Run generation evals and optionally write evals/results/<run_id>/."""
    evals = load_evals_config()
    retrieval = load_retrieval_config()
    generation = load_generation_config()
    embedding = load_embedding_config()
    records = select_goldens(
        load_goldens(evals, split=split or evals.split),
        limit=limit,
        sample=sample,
        seed=seed,
    )
    from evals.generation.stages import collect_stage, decision_hash, validate_snapshot

    saved = {}
    metadata = {"stage": stage}
    if stage == "generator":
        snapshot, digest, saved = validate_snapshot(contexts, split or evals.split, records, evals)
        metadata.update(snapshot_sha256=digest, embedding_provider=snapshot.embedding["provider"],
                        embedding_model_id=snapshot.embedding["model_id"],
                        collection=snapshot.embedding["collection_name"],
                        retrieval_settings=snapshot.retrieval, corpus_sha256=snapshot.corpus_sha256,
                        top_k=snapshot.retrieval["top_k"],
                        confidence_threshold=snapshot.retrieval["confidence_threshold"])
    if common_rules or stage == "agent":
        metadata.update(prompt_sha256=decision_hash(), common_rules=True)
    if stage == "agent":
        metadata["agent_model"] = load_generation_config("agent").model_id
    require_generation_runtime(generation)
    judge = None if skip_deepeval else build_judge(evals)
    run_id = new_run_id(stage)
    config_payload = {
        **_config_payload(run_id, evals, retrieval, generation, embedding, records),
        **metadata,
        "split": split or evals.split,
        "skip_deepeval": skip_deepeval,
        "limit": limit,
        "sample": sample,
        "seed": seed,
    }
    directory_path = run_dir(run_id)
    logger = setup_eval_logging(directory_path / "run.log")
    if write_bundle:
        write_json(directory_path / "config.json", config_payload)
    logger.info(
        "generation start queries=%s split=%s top_k=%s skip_deepeval=%s sample=%s seed=%s ids=%s",
        len(records),
        split or evals.split,
        retrieval.top_k,
        skip_deepeval,
        sample,
        seed,
        ",".join(record.golden_id for record in records),
    )
    if judge is not None:
        logger.info("judge ready provider=%s model=%s", evals.judge.provider, evals.judge.model_id)
    if records and stage != "generator":
        get_embedder()

    max_errors = evals.generation_eval.max_consecutive_errors
    streak = ErrorStreak(max_errors)
    stopped = None
    generated = []
    total = len(records)
    for index, record in enumerate(records, start=1):
        try:
            if stage == "generation":
                payload = await collect_answer(record.tenant_id, record.input)
            else:
                payload = await collect_stage(record, stage, saved, common_rules)
        except Exception as error:
            logger.exception("answer failed %s/%s golden_id=%s", index, total, record.golden_id)
            payload = {"error": error_text(error)}
        else:
            log_progress(
                "answer",
                index,
                total,
                record.golden_id,
                latency_ms=payload["latency_ms"],
                ttft_ms=payload["ttft_ms"] if payload["ttft_ms"] is not None else "none",
                hits=len(payload['result'].chunks) if payload['result'] is not None else 0,
                llm_skipped=payload["llm_skipped"],
            )
        payload["record"] = record
        generated.append(payload)
        if write_bundle:
            append_jsonl(directory_path / "answers.jsonl", _answer_fields(payload))
        if streak.record("error" in payload):
            stopped = f"answering: {max_errors} consecutive errors"
            break

    scoring_streak = ErrorStreak(max_errors)
    per_query = score_generation_rows(
        generated,
        evals,
        generation,
        skip_deepeval=skip_deepeval or stopped is not None,
        judge=None if stopped else judge,
        output_path=(directory_path / "per_query.jsonl") if write_bundle else None,
        streak=scoring_streak,
    )
    if scoring_streak.stopped:
        stopped = f"scoring: {max_errors} consecutive errors"
    if stopped:
        logger.error("generation stopped early: %s", stopped)
    metrics = aggregate_generation_metrics(per_query, evals.bootstrap_samples, stopped)
    if stage == "agent":
        from collections import Counter
        rows = [row for row in per_query if "route" in row]
        factual = [row for row in rows if row["outcome"] == "answered"]
        metrics["agent"] = {
            "routes": dict(Counter(row["route"] for row in rows)),
            "outcomes": dict(Counter(row["outcome"] for row in rows)),
            "attempted": len(per_query), "completed": len(rows),
            "grounding_failures": sum(row["grounding_failure"] for row in rows),
            "with_sources": sum(row["evidence_present"] for row in factual),
            "factual_answers": len(factual),
            "searches": sum(row["searches"] for row in rows),
            "generations": sum(row["generations"] for row in rows),
            "model_calls": sum(len(row["usage"]) for row in rows),
        }
    usage = judge_usage_totals(judge)
    if usage is not None:
        metrics["judge_usage"] = usage
        log_judge_usage(judge)
    directory = None
    if write_bundle:
        directory = str(write_run_bundle(run_id, config_payload, metrics, per_query))
        logger.info("generation done run_id=%s results=%s", run_id, directory)
    else:
        logger.info("generation done run_id=%s results=none", run_id)
    return {"run_id": run_id, "directory": directory, "metrics": metrics, "config": config_payload}
