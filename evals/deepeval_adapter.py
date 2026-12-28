"""Map canonical goldens onto DeepEval retrieval metrics."""
from __future__ import annotations

import os
from typing import Any, Callable

from evals.bootstrap import ensure_import_paths

ensure_import_paths()

from evals.golden_loader import GoldenRecord
from voicerag.core.config import EvalsConfig, load_environment
from voicerag.core.models import RetrievalResult
from voicerag.retrieval.search import chunk_context_text

# DeepEval retrieval metrics require actual_output even when generation is not scored yet.
RETRIEVAL_ONLY_ACTUAL_OUTPUT = ""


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


def build_generation_metric(name: str, judge, criteria: str = "") -> Any:
    """Instantiate one DeepEval generation metric in score-only mode."""
    from deepeval.metrics import AnswerRelevancyMetric, FaithfulnessMetric, GEval
    from deepeval.test_case import LLMTestCaseParams

    if name == "faithfulness":
        return FaithfulnessMetric(model=judge, include_reason=True, threshold=None)
    if name == "answer_relevancy":
        return AnswerRelevancyMetric(model=judge, include_reason=True, threshold=None)
    if name == "correctness":
        return GEval(
            name="Correctness",
            criteria=criteria,
            evaluation_params=[
                LLMTestCaseParams.INPUT,
                LLMTestCaseParams.ACTUAL_OUTPUT,
                LLMTestCaseParams.EXPECTED_OUTPUT,
            ],
            model=judge,
            threshold=None,
        )
    raise ValueError(f"Unsupported generation metric: {name}")


def measure_generation_metrics(
    record: GoldenRecord,
    result: RetrievalResult,
    actual_output: str,
    metric_names: list[str],
    *,
    judge=None,
    criteria: str = "",
    metric_factory: Callable[[str, Any], Any] | None = None,
    test_case_factory: Callable[[dict[str, Any]], Any] | None = None,
) -> dict[str, dict[str, Any]]:
    """Score one generated answer with the selected DeepEval metrics."""
    fields = test_case_fields(record, result, actual_output=actual_output)
    if test_case_factory is None:
        from deepeval.test_case import LLMTestCase

        test_case = LLMTestCase(**fields)
    else:
        test_case = test_case_factory(fields)
    factory = metric_factory or (lambda name, active_judge: build_generation_metric(name, active_judge, criteria))
    scores: dict[str, dict[str, Any]] = {}
    for name in metric_names:
        metric = factory(name, judge)
        metric.measure(test_case)
        scores[name] = {
            "score": None if metric.score is None else float(metric.score),
            "reason": getattr(metric, "reason", None),
        }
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


def build_judge(config: EvalsConfig):
    """Create the OpenRouter judge client used by DeepEval metrics."""
    load_environment()
    api_key = os.getenv("OPENROUTER_API_KEY")
    if not api_key:
        raise RuntimeError("OPENROUTER_API_KEY is required for DeepEval retrieval metrics")
    from deepeval.models import OpenAIModel

    return OpenAIModel(
        model=config.judge.model_id,
        api_key=api_key,
        base_url=config.judge.api_base_url,
        temperature=0,
    )


def build_metric(name: str, judge) -> Any:
    """Instantiate one DeepEval retrieval metric in score-only mode."""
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
    return mapping[name](model=judge, include_reason=True, threshold=None)


def measure_metrics(
    record: GoldenRecord,
    result: RetrievalResult,
    metric_names: list[str],
    *,
    judge=None,
    metric_factory: Callable[[str, Any], Any] | None = None,
    test_case_factory: Callable[[dict[str, Any]], Any] | None = None,
) -> dict[str, dict[str, Any]]:
    """Score one golden with the selected DeepEval metrics."""
    fields = test_case_fields(record, result)
    if test_case_factory is None:
        from deepeval.test_case import LLMTestCase

        test_case = LLMTestCase(**fields)
    else:
        test_case = test_case_factory(fields)
    factory = metric_factory or build_metric
    scores: dict[str, dict[str, Any]] = {}
    for name in metric_names:
        metric = factory(name, judge)
        metric.measure(test_case)
        scores[name] = {
            "score": None if metric.score is None else float(metric.score),
            "reason": getattr(metric, "reason", None),
        }
    return scores
