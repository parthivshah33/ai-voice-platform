# Local RAG chat prototype

The Streamlit client compares a multi-turn Agno conversation with the standalone retrieve-first baseline.

## Start

From the repository root, with Qdrant running and the backend environment active:

```powershell
uv sync --project backend --locked --extra voice --extra eval --extra ui --inexact
$env:HF_HUB_OFFLINE = "1"
python -m streamlit run backend/scripts/chat_ui.py
```

Open [http://127.0.0.1:8501](http://127.0.0.1:8501).

- **Agent conversation** uses the same per-chat agent as `python -m voicerag.agent`. It resolves follow-ups from history and searches when recent passages do not cover the question.
- **Standalone RAG** retrieves and answers on every turn, like the generation CLI, and keeps a short text history.

The sidebar shows search count, timings and the last search query and passages for this turn. New chat, tenant changes and path changes reset history. Keep the server on loopback.
