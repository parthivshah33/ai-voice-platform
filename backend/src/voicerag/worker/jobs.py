"""Run one queued ingestion job through the same pipeline as the CLI."""
from __future__ import annotations

import asyncio
import logging

from sqlalchemy.engine import Engine

from voicerag.core.errors import ConfigError, NoContentError, UnsafeUrlError
from voicerag.core.models import IngestionJobRecord
from voicerag.infra.database import claim_next_job, fail_job, finish_job, set_job_stage
from voicerag.ingestion.pipeline import crawl_and_ingest, tenant_output_dir

logger = logging.getLogger(__name__)


def safe_error(error: Exception) -> str:
    """Describe a failure without paths, URLs or provider messages."""
    if isinstance(error, UnsafeUrlError):
        return "A source URL is blocked as unsafe."
    if isinstance(error, NoContentError):
        return "No readable text was found at those URLs."
    if isinstance(error, ConfigError):
        return "The tenant or ingestion configuration is invalid."
    return f"Ingestion failed ({type(error).__name__}). See the worker log."


def run_next_job(engine: Engine, ingest=crawl_and_ingest) -> IngestionJobRecord | None:
    """Claim and run the oldest queued job. Returns None when the queue is empty."""
    job = claim_next_job(engine)
    if job is None:
        return None
    logger.info("Running job %s for tenant %s", job.id, job.tenant_id)
    # A folder per job keeps the CLI's crawl, which the golden evals use, untouched.
    output_dir = tenant_output_dir(job.tenant_id) / "jobs" / job.id
    try:
        summary = asyncio.run(
            ingest(
                job.tenant_id,
                output_dir=output_dir,
                max_pages_per_seed=job.max_pages,
                on_stage=lambda stage: set_job_stage(engine, job.id, stage),
            )
        )
        return finish_job(
            engine, job.id, pages=summary.pages, chunks=summary.chunks, points=summary.points
        )
    except Exception as error:
        logger.exception("Job %s for tenant %s failed", job.id, job.tenant_id)
        return fail_job(engine, job.id, safe_error(error))
