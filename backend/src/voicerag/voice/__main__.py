"""Local-only Pipecat runner. Parse tenant before the built-in transport flags."""
import argparse
import logging
import os
import sys

from voicerag.core.config import load_environment, load_tenant_config
from voicerag.rag.pipeline import local_session


async def bot(runner_args):
    from voicerag.voice.pipeline import run_call

    await run_call(runner_args.webrtc_connection, session, key, fixed=args.fixed_reply)


def _runner_argv(port, allowed_origins):
    from voicerag.voice.launch import pipecat_argv

    return pipecat_argv(sys.argv[0], port, allowed_origins)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tenant", required=True)
    parser.add_argument("--fixed-reply", action="store_true", help="Speech spike without models or search")
    parser.add_argument("--port", default=7860, type=int)
    parser.add_argument(
        "--allowed-origins",
        nargs="*",
        default=None,
        help="Browser origins allowed to call the local voice server. Defaults to the Next.js widget.",
    )
    args = parser.parse_args()
    load_environment()
    key = os.getenv("DEEPGRAM_API_KEY", "").strip()
    if not key:
        parser.error("DEEPGRAM_API_KEY is required")
    from contextlib import nullcontext
    from types import SimpleNamespace

    from loguru import logger
    from pipecat.runner.run import main

    tenant = load_tenant_config(args.tenant)
    resource = nullcontext(SimpleNamespace(tenant=tenant)) if args.fixed_reply else local_session(tenant)
    sys.argv = _runner_argv(args.port, args.allowed_origins)
    logging.basicConfig(level=logging.WARNING)
    logging.getLogger("voicerag.agent.conversation").setLevel(logging.INFO)
    logger.disable("pipecat")
    with resource as session:
        main()
