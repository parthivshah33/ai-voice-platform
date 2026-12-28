"""Custom generation measurements that DeepEval does not provide."""
from __future__ import annotations

from typing import Iterable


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


def length_and_latency(rows: Iterable[dict]) -> dict[str, float | None]:
    """Summarize answer length and time to first token."""
    items = list(rows)
    lengths = [float(row["answer_length"]) for row in items]
    ttft = [float(row["ttft_ms"]) for row in items if row.get("ttft_ms") is not None]
    return {
        "mean_answer_length": (sum(lengths) / len(lengths)) if lengths else None,
        "mean_ttft_ms": (sum(ttft) / len(ttft)) if ttft else None,
    }
