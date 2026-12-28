"""Shared tenant-agnostic prompt builder."""
import unittest
from pathlib import Path

from voicerag.core.config import load_tenant_config
from voicerag.core.models import Chunk, RetrievalResult, ScoredChunk, Turn
from voicerag.generation.prompts import SHARED_SYSTEM_TEMPLATE, build_messages


def _context() -> RetrievalResult:
    chunk = Chunk(
        chunk_id="c1",
        tenant_id="tenant-a",
        source_type="website",
        url="https://example.com/charges",
        title="Charges",
        context="Charges",
        text="Equity delivery is free.",
        tokens=4,
        chunk_index=0,
    )
    return RetrievalResult(
        query="delivery brokerage",
        chunks=[ScoredChunk(chunk=chunk, score=0.9)],
        is_confident=True,
    )


class PromptBuilderTests(unittest.TestCase):
    def test_shared_template_has_no_tenant_or_broker_literals(self) -> None:
        lowered = SHARED_SYSTEM_TEMPLATE.lower()
        self.assertNotIn("zerodha", lowered)
        self.assertNotIn("broker", lowered)
        self.assertNotIn("kite", lowered)

    def test_build_messages_fills_tenant_yaml_and_wraps_retrieved_text(self) -> None:
        tenant = load_tenant_config("zerodha")
        messages = build_messages(
            tenant,
            "delivery brokerage",
            _context(),
            [Turn(role="user", text="hello"), Turn(role="assistant", text="hi")],
            refusal_text="I don't know.",
        )
        system = messages[0]["content"]
        self.assertEqual(messages[0]["role"], "system")
        self.assertIn(tenant.display_name, system)
        self.assertIn(tenant.site_url, system)
        self.assertIn(tenant.policy_lines[0], system)
        self.assertIn("BEGIN RETRIEVED WEBSITE TEXT", system)
        self.assertIn("Equity delivery is free.", system)
        self.assertIn("END RETRIEVED WEBSITE TEXT", system)
        self.assertEqual(messages[-1], {"role": "user", "content": "delivery brokerage"})

    def test_prompt_module_does_not_import_agno(self) -> None:
        source = Path(__file__).resolve().parents[2] / "src" / "voicerag" / "generation" / "prompts.py"
        text = source.read_text(encoding="utf-8")
        self.assertNotIn("import agno", text)
        self.assertNotIn("from agno", text)


if __name__ == "__main__":
    unittest.main()
