"""Run a single query or a multi-turn console session."""
import argparse
import asyncio

from voicerag.agent.conversation import Conversation
from voicerag.core.config import load_tenant_config
from voicerag.rag.pipeline import local_session


async def chat(session, query):
    conversation = Conversation(session)
    try:
        while True:
            text = query if query is not None else await asyncio.to_thread(input, "> ")
            if text.strip() in {"/exit", "/quit"}:
                break
            async for part in conversation.respond(text):
                print(part.text, flush=True)
                conversation.mark_delivered(part.turn_id, part.number, confirmed=True)
            record = conversation.last
            print(record.route, record.outcome, record.sources, record.timings, record.usage)
            if query is not None:
                break
    except EOFError:
        pass
    finally:
        await conversation.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tenant", required=True)
    parser.add_argument("--query")
    args = parser.parse_args()
    with local_session(load_tenant_config(args.tenant)) as rag:
        asyncio.run(chat(rag, args.query))


if __name__ == "__main__":
    main()
