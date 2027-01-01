"""CLI: python -m voicerag.api. Run one API process."""
from __future__ import annotations

import logging

import uvicorn

from voicerag.api.main import create_app
from voicerag.core.config import load_api_config


def main() -> None:
    logging.basicConfig(level=logging.WARNING, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    # Turn outcomes and timings only. Caller text is never logged.
    logging.getLogger("voicerag.agent.conversation").setLevel(logging.INFO)
    config = load_api_config()
    uvicorn.run(create_app(config=config), host=config.host, port=config.port)


if __name__ == "__main__":
    main()
