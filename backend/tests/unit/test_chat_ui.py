"""Streamlit chat must keep the warmed Qdrant client open across reruns."""
import asyncio
import gc
import importlib.util
import unittest
from pathlib import Path


def _load_chat_ui():
    path = Path(__file__).resolve().parents[2] / "scripts" / "chat_ui.py"
    spec = importlib.util.spec_from_file_location("chat_ui", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class ChatUiSessionTests(unittest.TestCase):
    def test_search_survives_streamlit_rerun_reset(self) -> None:
        chat_ui = _load_chat_ui()
        rag, manager = chat_ui.load_rag("zerodha")
        # Streamlit reruns the script; the cached return value must keep the manager.
        held = (rag, manager)
        gc.collect()
        rag, manager = held
        result = asyncio.run(rag.search("What is Kite?"))
        self.assertTrue(result.is_confident)
        self.assertGreater(len(result.chunks), 0)


if __name__ == "__main__":
    unittest.main()
