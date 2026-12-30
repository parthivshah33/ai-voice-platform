"""Map canonical goldens onto DeepEval retrieval metrics."""
from __future__ import annotations

import os
from typing import Any, Callable

from evals.bootstrap import ensure_import_paths

ensure_import_paths()

from evals.golden_loader import GoldenRecord, load_goldens
from evals.run_log import get_eval_logger
from voicerag.core.config import EvalsConfig, GEvalConfig, load_environment
from voicerag.core.models import RetrievalResult
from voicerag.retrieval.search import chunk_context_text

# DeepEval retrieval metrics require actual_output even when generation is not scored yet.
RETRIEVAL_ONLY_ACTUAL_OUTPUT = ""
REFUSAL_CORRECTNESS_REASON = "The answer was a refusal on an answerable question."
# Metric attribute holding the items that line up with metric.verdicts.
CHECKED_ITEMS = {"faithfulness": "claims", "answer_relevancy": "statements"}


def error_text(error: BaseException) -> str:
    """Describe an exception for a result row."""
    return f"{type(error).__name__}: {error}"


def retrieval_context_from_result(result: RetrievalResult) -> list[str]:
    """Return retrieved chunk texts in rank order."""
    return [chunk_context_text(scored.chunk) for scored in result.chunks]


def test_case_fields(
    record: GoldenRecord,
    result: RetrievalResult,
    actual_output: str | None = None,
) -> dict[str, Any]:
    """Build the canonical DeepEval LLMTestCase fields for one golden."""
    return {
        "input": record.input,
        "expected_output": record.expected_output,
        "retrieval_context": retrieval_context_from_result(result),
        "actual_output": RETRIEVAL_ONLY_ACTUAL_OUTPUT if actual_output is None else actual_output,
    }


def generation_metrics_for_record(record: GoldenRecord, configured: list[str]) -> list[str]:
    """Choose generation metrics. Unanswerable rows use custom refusal metrics only."""
    if not record.answerable or not record.expected_output:
        return []
    allowed = {"faithfulness", "answer_relevancy", "correctness"}
    return [name for name in configured if name in allowed]


def _score_payload(score: float | None, reason: str | None, threshold: float | None) -> dict[str, Any]:
    payload: dict[str, Any] = {"score": None if score is None else float(score)}
    if reason is not None:
        payload["reason"] = reason
    if threshold is not None:
        payload["threshold"] = threshold
        payload["passed"] = None if score is None else float(score) >= threshold
    return payload


def _metric_payload(metric: Any, threshold: float | None = None) -> dict[str, Any]:
    """Return the score, plus a reason and pass result only when they exist."""
    return _score_payload(metric.score, getattr(metric, "reason", None), threshold)


def _failed_checks(name: str, metric: Any, penalize_ambiguous_claims: bool) -> list[dict[str, Any]]:
    """List the claims or statements that lowered a metric's score."""
    verdicts = list(getattr(metric, "verdicts", None) or [])
    items = list(getattr(metric, CHECKED_ITEMS[name], None) or [])
    if len(items) != len(verdicts):
        # Dropped verdicts break the pairing, so keep the reason without guessing the item.
        items = [None] * len(verdicts)
    failing = {"no"}
    if name == "faithfulness" and penalize_ambiguous_claims:
        failing.add("borderline")
    checks = []
    for item, verdict in zip(items, verdicts):
        if verdict is None:
            continue
        label = str(getattr(verdict.verdict, "value", verdict.verdict)).strip().lower()
        if label in failing:
            checks.append(
                {"text": None if item is None else str(item), "verdict": label, "reason": getattr(verdict, "reason", None)}
            )
    return checks


def refusal_scores(metric_names: list[str], thresholds: dict[str, float | None] | None = None) -> dict[str, dict[str, Any]]:
    """Score a refusal on an answerable question without calling the judge."""
    if "correctness" not in metric_names:
        return {}
    threshold = (thresholds or {}).get("correctness")
    return {"correctness": _score_payload(0.0, REFUSAL_CORRECTNESS_REASON, threshold)}


def build_generation_metric(
    name: str,
    judge,
    correctness: GEvalConfig | None = None,
    *,
    threshold: float | None = None,
    penalize_ambiguous_claims: bool = True,
) -> Any:
    """Instantiate one DeepEval generation metric. No threshold means score-only mode."""
    from deepeval.metrics import AnswerRelevancyMetric, FaithfulnessMetric, GEval
    from deepeval.metrics.g_eval import Rubric
    from deepeval.test_case import SingleTurnParams

    if name == "faithfulness":
        return FaithfulnessMetric(
            model=judge,
            include_reason=False,
            threshold=threshold,
            penalize_ambiguous_claims=penalize_ambiguous_claims,
        )
    if name == "answer_relevancy":
        return AnswerRelevancyMetric(model=judge, include_reason=False, threshold=threshold)
    if name == "correctness":
        if correctness is None:
            raise ValueError("geval_correctness is required for the correctness metric")
        return GEval(
            name="Correctness",
            evaluation_steps=list(correctness.evaluation_steps),
            rubric=[Rubric(score_range=level.score_range, expected_outcome=level.expected_outcome) for level in correctness.rubric],
            evaluation_params=[
                SingleTurnParams.INPUT,
                SingleTurnParams.ACTUAL_OUTPUT,
                SingleTurnParams.EXPECTED_OUTPUT,
            ],
            model=judge,
            threshold=threshold,
        )
    raise ValueError(f"Unsupported generation metric: {name}")


def measure_generation_metrics(
    record: GoldenRecord,
    result: RetrievalResult,
    actual_output: str,
    metric_names: list[str],
    *,
    judge=None,
    correctness: GEvalConfig | None = None,
    thresholds: dict[str, float | None] | None = None,
    penalize_ambiguous_claims: bool = True,
    metric_factory: Callable[[str, Any], Any] | None = None,
    test_case_factory: Callable[[dict[str, Any]], Any] | None = None,
    metric_cache: dict[str, Any] | None = None,
) -> dict[str, dict[str, Any]]:
    """Score one generated answer. A failing metric is recorded and the rest continue."""
    fields = test_case_fields(record, result, actual_output=actual_output)
    limits = thresholds or {}
    factory = metric_factory or (
        lambda name, active_judge: build_generation_metric(
            name,
            active_judge,
            correctness,
            threshold=limits.get(name),
            penalize_ambiguous_claims=penalize_ambiguous_claims,
        )
    )
    scores: dict[str, dict[str, Any]] = {}
    cache = metric_cache if metric_cache is not None else {}
    for name in metric_names:
        try:
            if test_case_factory is None:
                from deepeval.test_case import LLMTestCase

                test_case = LLMTestCase(**fields)
            else:
                test_case = test_case_factory(fields)
            metric = cache.get(name)
            if metric is None:
                metric = factory(name, judge)
                cache[name] = metric
            metric.measure(test_case)
            payload = _metric_payload(metric, limits.get(name))
            if name in CHECKED_ITEMS:
                checks = _failed_checks(name, metric, penalize_ambiguous_claims)
                if checks:
                    payload["failed_checks"] = checks
            scores[name] = payload
        except Exception as error:
            get_eval_logger().exception("score failed golden_id=%s metric=%s", record.golden_id, name)
            cache.pop(name, None)
            scores[name] = {"score": None, "error": error_text(error)}
    return scores


def metrics_for_record(record: GoldenRecord, configured: list[str]) -> list[str]:
    """Choose DeepEval metrics: recall/precision need an answerable expected output."""
    selected: list[str] = []
    for name in configured:
        if name in {"contextual_recall", "contextual_precision"}:
            if record.answerable and record.expected_output:
                selected.append(name)
        elif name == "contextual_relevancy":
            selected.append(name)
    return selected


def _answerable_reuse_count(config: EvalsConfig) -> int:
    """Estimate how often a metric prefix is reused on the configured split."""
    records = load_goldens(config, split=config.split)
    return max(sum(1 for record in records if record.answerable and record.expected_output), 1)


def build_judge(config: EvalsConfig):
    """Create the DeepEval judge from the resolved eval task in llm.yaml."""
    load_environment()
    api_key = os.getenv(config.judge.api_key_env)
    if not api_key:
        raise RuntimeError(f"{config.judge.api_key_env} is required for DeepEval judge provider {config.judge.provider}")
    if config.judge.client == "gemini":
        from evals.gemini_judge import PacedGeminiModel

        return PacedGeminiModel(
            requests_per_minute=config.gemini_requests_per_minute,
            model=config.judge.model_id,
            api_key=api_key,
            temperature=0,
        )
    generation_kwargs = {"reasoning_effort": config.judge.reasoning_effort} if config.judge.reasoning_effort else {}
    temperature = 0 if not config.judge.reasoning_effort else 1
    if config.judge.provider == "openai":
        from evals.openai_judge import CachedOpenAIJudge

        return CachedOpenAIJudge(
            expected_reuses=_answerable_reuse_count(config),
            model=config.judge.model_id,
            api_key=api_key,
            base_url=config.judge.api_base_url,
            temperature=temperature,
            generation_kwargs=generation_kwargs,
        )
    from deepeval.models import OpenAIModel

    return OpenAIModel(
        model=config.judge.model_id,
        api_key=api_key,
        base_url=config.judge.api_base_url,
        temperature=temperature,
        generation_kwargs=generation_kwargs,
    )


def build_metric(name: str, judge, threshold: float | None = None) -> Any:
    """Instantiate one DeepEval retrieval metric. No threshold means score-only mode."""
    from deepeval.metrics import (
        ContextualPrecisionMetric,
        ContextualRecallMetric,
        ContextualRelevancyMetric,
    )

    mapping = {
        "contextual_recall": ContextualRecallMetric,
        "contextual_precision": ContextualPrecisionMetric,
        "contextual_relevancy": ContextualRelevancyMetric,
    }
    if name not in mapping:
        raise ValueError(f"Unsupported retrieval metric: {name}")
    return mapping[name](model=judge, include_reason=False, threshold=threshold)


def measure_metrics(
    record: GoldenRecord,
    result: RetrievalResult,
    metric_names: list[str],
    *,
    judge=None,
    thresholds: dict[str, float | None] | None = None,
    metric_factory: Callable[[str, Any], Any] | None = None,
    test_case_factory: Callable[[dict[str, Any]], Any] | None = None,
    metric_cache: dict[str, Any] | None = None,
) -> dict[str, dict[str, Any]]:
    """Score one golden with the selected DeepEval metrics."""
    fields = test_case_fields(record, result)
    if test_case_factory is None:
        from deepeval.test_case import LLMTestCase

        test_case = LLMTestCase(**fields)
    else:
        test_case = test_case_factory(fields)
    limits = thresholds or {}
    factory = metric_factory or (lambda name, active_judge: build_metric(name, active_judge, limits.get(name)))
    scores: dict[str, dict[str, Any]] = {}
    cache = metric_cache if metric_cache is not None else {}
    for name in metric_names:
        metric = cache.get(name)
        if metric is None:
            metric = factory(name, judge)
            cache[name] = metric
        metric.measure(test_case)
        scores[name] = _metric_payload(metric, limits.get(name))
    return scores


def judge_usage_totals(judge) -> dict[str, int] | None:
    """Return cumulative judge token usage when the judge records it."""
    totals = getattr(judge, "usage_totals", None)
    if not isinstance(totals, dict):
        return None
    return {key: int(totals.get(key, 0)) for key in ("input_tokens", "cached_tokens", "cache_write_tokens", "output_tokens", "calls")}
