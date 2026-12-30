"""Custom generation measurements that DeepEval does not provide."""
from __future__ import annotations

from typing import Any, Iterable

from evals.metrics import percentile


def normalize_answer(text: str) -> str:
    """Normalize an answer for refusal comparison."""
    return " ".join(text.strip().lower().split())


def is_refusal(answer: str, *, refusal_text: str, llm_skipped: bool) -> bool:
    """Return True when the LLM was skipped or the answer is the configured refusal."""
    if llm_skipped:
        return True
    return normalize_answer(answer) == normalize_answer(refusal_text)


def refusal_rates(rows: Iterable[dict]) -> dict[str, float | int]:
    """Compute refusal accuracy and false-refusal rate from scored rows."""
    items = list(rows)
    unanswerable = [row for row in items if not row["answerable"]]
    answerable = [row for row in answerable_rows(items)]
    refused_unanswerable = [row for row in unanswerable if row["refused"]]
    refused_answerable = [row for row in answerable if row["refused"]]
    return {
        "unanswerable": len(unanswerable),
        "answerable": len(answerable),
        "refusal_accuracy": (len(refused_unanswerable) / len(unanswerable)) if unanswerable else 0.0,
        "false_refusal_rate": (len(refused_answerable) / len(answerable)) if answerable else 0.0,
        "false_refusals": len(refused_answerable),
    }


def answerable_rows(items: list[dict]) -> list[dict]:
    """Return answerable fixture rows."""
    return [row for row in items if row["answerable"]]


def answer_length_fields(answer: str, max_answer_words: int) -> dict[str, int | bool]:
    """Count words and flag an answer that is too long to speak comfortably."""
    words = len(answer.split())
    return {"answer_words": words, "too_long": words > max_answer_words}


def length_and_latency(rows: Iterable[dict]) -> dict[str, Any]:
    """Summarize answer length and time to first token for generated answers."""
    items = list(rows)
    lengths = [float(row["answer_length"]) for row in items]
    ttft = [float(row["ttft_ms"]) for row in items if row.get("ttft_ms") is not None and not row.get("llm_skipped")]
    long_answers = sum(1 for row in items if row.get("too_long"))
    return {
        "mean_answer_length": (sum(lengths) / len(lengths)) if lengths else None,
        "mean_ttft_ms": (sum(ttft) / len(ttft)) if ttft else None,
        "p50_ttft_ms": percentile(ttft, 50),
        "p95_ttft_ms": percentile(ttft, 95),
        "long_answers": {"count": long_answers, "rate": (long_answers / len(items)) if items else 0.0},
    }
