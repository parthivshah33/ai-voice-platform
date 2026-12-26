"""Operational retrieval measurements that DeepEval does not provide."""
from __future__ import annotations

import math
import random
from typing import Iterable


def percentile(values: list[float], pct: float) -> float | None:
    """Return a nearest-rank percentile, or None when there are no values."""
    if not values:
        return None
    ordered = sorted(values)
    if len(ordered) == 1:
        return ordered[0]
    rank = (len(ordered) - 1) * (pct / 100.0)
    low = math.floor(rank)
    high = math.ceil(rank)
    if low == high:
        return ordered[low]
    weight = rank - low
    return ordered[low] * (1.0 - weight) + ordered[high] * weight


def latency_summary(latencies_ms: list[float]) -> dict[str, float | None]:
    """Return p50 and p95 retrieve() latency in milliseconds."""
    return {
        "p50_ms": percentile(latencies_ms, 50),
        "p95_ms": percentile(latencies_ms, 95),
    }


def confidence_rates(rows: Iterable[dict]) -> dict[str, float | int]:
    """Compute false-confident and false-refusal rates from mapped goldens."""
    items = list(rows)
    unanswerable = [row for row in items if not row["answerable"]]
    answerable = [row for row in items if row["answerable"]]
    false_confident = [row for row in unanswerable if row["is_confident"]]
    false_refusal = [row for row in answerable if not row["is_confident"]]
    return {
        "unanswerable": len(unanswerable),
        "answerable": len(answerable),
        "false_confident": len(false_confident),
        "false_refusal": len(false_refusal),
        "false_confident_rate": (len(false_confident) / len(unanswerable)) if unanswerable else 0.0,
        "false_refusal_rate": (len(false_refusal) / len(answerable)) if answerable else 0.0,
    }


def bootstrap_mean_ci(
    scores: list[float],
    samples: int,
    seed: int = 42,
    alpha: float = 0.05,
) -> dict[str, float | None]:
    """Bootstrap a mean and percentile confidence interval."""
    if not scores:
        return {"mean": None, "low": None, "high": None, "samples": samples}
    rng = random.Random(seed)
    means = []
    n = len(scores)
    for _ in range(samples):
        draw = [scores[rng.randrange(n)] for _ in range(n)]
        means.append(sum(draw) / n)
    means.sort()
    low_index = int((alpha / 2.0) * (samples - 1))
    high_index = int((1.0 - alpha / 2.0) * (samples - 1))
    return {
        "mean": sum(scores) / n,
        "low": means[low_index],
        "high": means[high_index],
        "samples": samples,
    }
