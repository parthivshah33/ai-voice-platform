"""Timestamped eval progress logs for live run supervision."""
from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

LOGGER_NAME = "evals"


def get_eval_logger() -> logging.Logger:
    """Return the eval logger, creating a stderr handler if needed."""
    logger = logging.getLogger(LOGGER_NAME)
    if not logger.handlers:
        setup_eval_logging()
    return logger


def setup_eval_logging(log_path: Path | None = None) -> logging.Logger:
    """Send eval progress to stderr and, when given, to a run log file."""
    logger = logging.getLogger(LOGGER_NAME)
    logger.setLevel(logging.INFO)
    logger.propagate = False
    for handler in list(logger.handlers):
        logger.removeHandler(handler)
        handler.close()
    formatter = logging.Formatter("%(asctime)s %(levelname)s %(message)s", "%Y-%m-%d %H:%M:%S")
    stream = logging.StreamHandler()
    stream.setFormatter(formatter)
    logger.addHandler(stream)
    if log_path is not None:
        log_path.parent.mkdir(parents=True, exist_ok=True)
        file_handler = logging.FileHandler(log_path, encoding="utf-8")
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
    return logger


def format_fields(**fields: Any) -> str:
    """Format key=value pairs for one progress line."""
    parts = []
    for key, value in fields.items():
        if isinstance(value, bool):
            rendered = "true" if value else "false"
        elif isinstance(value, float):
            rendered = f"{value:.0f}" if key.endswith("_ms") else f"{value:.4f}"
        else:
            rendered = str(value)
        parts.append(f"{key}={rendered}")
    return " ".join(parts)


def log_progress(stage: str, index: int, total: int, golden_id: str, **fields: Any) -> None:
    """Log one query's progress through an eval stage."""
    suffix = format_fields(**fields)
    message = f"{stage} {index}/{total} golden_id={golden_id}"
    if suffix:
        message = f"{message} {suffix}"
    get_eval_logger().info(message)


def log_judge_usage(judge) -> None:
    """Log running judge token totals when the judge records them."""
    totals = getattr(judge, "usage_totals", None)
    if not isinstance(totals, dict):
        return
    get_eval_logger().info(
        "judge_usage calls=%s input_tokens=%s cached_tokens=%s cache_write_tokens=%s output_tokens=%s",
        int(totals.get("calls", 0)),
        int(totals.get("input_tokens", 0)),
        int(totals.get("cached_tokens", 0)),
        int(totals.get("cache_write_tokens", 0)),
        int(totals.get("output_tokens", 0)),
    )
