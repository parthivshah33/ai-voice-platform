"""CLI: python -m voicerag.worker [--once]. Run one worker process."""
from __future__ import annotations

import argparse
import logging
import time

from voicerag.core.config import load_environment, load_worker_config
from voicerag.infra.database import fail_running_jobs, open_database
from voicerag.worker.jobs import run_next_job


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Run queued ingestion jobs.")
    parser.add_argument("--once", action="store_true", help="Handle at most one job, then exit")
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    load_environment()
    config = load_worker_config()
    engine = open_database()
    try:
        fail_running_jobs(engine, "The worker stopped while this job was running.")
        while True:
            job = run_next_job(engine)
            if args.once:
                return
            if job is None:
                time.sleep(config.poll_seconds)
    except KeyboardInterrupt:
        pass
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
