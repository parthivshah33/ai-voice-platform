"""Run the standalone RAG path."""
import argparse
import asyncio
from contextlib import aclosing

from voicerag.core.config import load_tenant_config
from voicerag.rag.pipeline import RagSession


async def run(tenant: str, query: str) -> None:
    response = await RagSession(tenant=load_tenant_config(tenant)).ask(query)
    async with aclosing(response.tokens) as tokens:
        async for token in tokens:
            print(token, end="", flush=True)
    print()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tenant", required=True)
    parser.add_argument("--query", required=True)
    args = parser.parse_args()
    asyncio.run(run(args.tenant, args.query))
