# Local RAG chat prototype

This Streamlit page is a development client for talking with the RAG agent while the retrieval stack is still being tuned. It calls the same `Conversation` and `RagSession` functions as the CLI. It is not the Phase 6 dashboard.

## Start

From the repository root, with Qdrant running and the backend environment active:

```powershell
uv sync --project backend --locked --extra voice --extra eval --extra ui --inexact
$env:HF_HUB_OFFLINE = "1"
python -m streamlit run backend/scripts/chat_ui.py
```

Open [http://127.0.0.1:8501](http://127.0.0.1:8501).

- **Agent conversation** uses routing, evidence reuse, and the same turn rules as `python -m voicerag.agent`.
- **Standalone RAG** retrieves and answers on every turn, like the generation CLI, and keeps a short text history.

The sidebar shows the last route, sources, timings, and retrieved passages. Keep this server on loopback.
