"""Local prototype chat for the RAG agent.

This is a development client of the same library functions as the CLI.
It is not the Phase 6 dashboard. Run from the repository root:

    python -m streamlit run backend/scripts/chat_ui.py
"""
from __future__ import annotations

import asyncio
import os
from typing import Any

import streamlit as st

from voicerag.agent.conversation import Conversation
from voicerag.core.config import load_tenant_config
from voicerag.core.models import RetrievalResult, Turn
from voicerag.core.paths import config_dir
from voicerag.generation.answer import answer
from voicerag.rag.pipeline import RagSession, local_session

os.environ.setdefault("HF_HUB_OFFLINE", "1")

TENANTS = sorted(path.stem for path in (config_dir() / "tenants").glob("*.yaml"))
_RAG_MANAGERS = []


def _loop() -> asyncio.AbstractEventLoop:
    loop = st.session_state.get("loop")
    if loop is None or loop.is_closed():
        loop = asyncio.new_event_loop()
        st.session_state.loop = loop
    return loop


def run(coro):
    return _loop().run_until_complete(coro)


@st.cache_resource(show_spinner="Loading the local retriever...")
def load_rag(tenant_id: str) -> RagSession:
    """Keep one warmed Qdrant client and embedder for this Streamlit process."""
    tenant = load_tenant_config(tenant_id)
    manager = local_session(tenant)
    rag = manager.__enter__()
    _RAG_MANAGERS.append(manager)
    return rag


def passages(result: RetrievalResult | None) -> list[dict[str, Any]]:
    if result is None:
        return []
    return [
        {
            "score": round(hit.score, 4),
            "chunk_id": hit.chunk.chunk_id,
            "title": hit.chunk.title,
            "url": hit.chunk.url,
            "text": hit.chunk.text,
        }
        for hit in result.chunks
    ]


def reset_chat() -> None:
    conversation = st.session_state.get("conversation")
    if conversation is not None:
        run(conversation.close())
    st.session_state.conversation = None
    st.session_state.messages = []
    st.session_state.rag_history = []
    st.session_state.last_debug = None


def conversation_for(rag: RagSession) -> Conversation:
    conversation = st.session_state.get("conversation")
    if conversation is None or conversation.closed:
        conversation = Conversation(rag)
        st.session_state.conversation = conversation
    return conversation


async def ask_agent(rag: RagSession, question: str) -> tuple[str, dict[str, Any]]:
    conversation = conversation_for(rag)
    record = await conversation.chat(question)
    result = record.result
    return record.reply, {
        "mode": "agent",
        "route": record.route,
        "outcome": record.outcome,
        "rewritten": record.rewritten,
        "sources": record.sources,
        "timings_ms": record.timings,
        "searches": record.searches,
        "generations": record.generations,
        "is_confident": None if result is None else result.is_confident,
        "query": None if result is None else result.query,
        "passages": passages(result),
    }


async def ask_rag(rag: RagSession, question: str) -> tuple[str, dict[str, Any]]:
    history: list[Turn] = st.session_state.rag_history
    result = await rag.search(question)
    reply = "".join(
        [
            piece
            async for piece in answer(
                rag.tenant.tenant_id,
                question,
                result,
                history,
                tenant=rag.tenant,
            )
        ]
    )
    history.append(Turn(role="user", text=question))
    history.append(Turn(role="assistant", text=reply))
    return reply, {
        "mode": "rag",
        "route": "standalone",
        "outcome": "answered" if result.is_confident else "refused",
        "rewritten": question,
        "sources": [hit.chunk.chunk_id for hit in result.chunks],
        "timings_ms": {},
        "searches": 1,
        "generations": 1 if result.is_confident else 0,
        "is_confident": result.is_confident,
        "query": result.query,
        "passages": passages(result),
    }


def render_debug(debug: dict[str, Any] | None) -> None:
    if not debug:
        st.caption("Ask a question to see retrieval details.")
        return
    st.write(
        {
            "mode": debug["mode"],
            "route": debug["route"],
            "outcome": debug["outcome"],
            "rewritten": debug["rewritten"],
            "is_confident": debug["is_confident"],
            "sources": debug["sources"],
            "searches": debug["searches"],
            "generations": debug["generations"],
            "timings_ms": debug["timings_ms"],
        }
    )
    if not debug["passages"]:
        st.caption("No retrieved passages on this turn.")
        return
    for index, hit in enumerate(debug["passages"], start=1):
        label = f"{index}. {hit['title'] or hit['chunk_id']} ({hit['score']})"
        with st.expander(label):
            st.caption(hit["chunk_id"])
            if hit["url"]:
                st.markdown(f"[{hit['url']}]({hit['url']})")
            st.write(hit["text"])


def main() -> None:
    st.set_page_config(page_title="RAG agent chat", layout="wide")
    st.title("RAG agent chat")
    st.caption(
        "Local prototype. Same Conversation and RAG functions as the CLI. "
        "Not the Phase 6 dashboard."
    )

    if "messages" not in st.session_state:
        reset_chat()

    with st.sidebar:
        tenant_id = st.selectbox("Tenant", TENANTS, index=0)
        mode = st.radio(
            "Path",
            ("Agent conversation", "Standalone RAG"),
            help="Agent conversation uses routing, reuse, and refusals. Standalone RAG retrieves and answers every turn.",
        )
        if st.button("New chat"):
            reset_chat()
            st.rerun()
        st.divider()
        st.subheader("Last turn")
        render_debug(st.session_state.get("last_debug"))

    rag = load_rag(tenant_id)
    if st.session_state.get("active_tenant") != tenant_id or st.session_state.get("active_mode") != mode:
        reset_chat()
        st.session_state.active_tenant = tenant_id
        st.session_state.active_mode = mode

    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.write(message["content"])
            debug = message.get("debug")
            if debug and debug.get("passages"):
                with st.expander("Retrieved passages"):
                    for hit in debug["passages"]:
                        st.markdown(f"**{hit['score']}** · `{hit['chunk_id']}` · {hit['title']}")
                        st.write(hit["text"])

    prompt = st.chat_input("Ask about the company")
    if not prompt:
        return

    st.session_state.messages.append({"role": "user", "content": prompt})
    try:
        with st.spinner("Working..."):
            if mode == "Agent conversation":
                reply, debug = run(ask_agent(rag, prompt))
            else:
                reply, debug = run(ask_rag(rag, prompt))
    except Exception as error:
        reply = "The chat turn failed. Check the terminal for details."
        debug = {
            "mode": "error",
            "route": "",
            "outcome": type(error).__name__,
            "rewritten": prompt,
            "sources": [],
            "timings_ms": {},
            "searches": 0,
            "generations": 0,
            "is_confident": None,
            "query": prompt,
            "passages": [],
        }
        st.exception(error)

    st.session_state.messages.append({"role": "assistant", "content": reply, "debug": debug})
    st.session_state.last_debug = debug
    st.rerun()


if __name__ == "__main__":
    main()
