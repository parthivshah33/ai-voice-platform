"""Generation import and tenant-branch boundaries."""
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2] / "src" / "voicerag" / "generation"


class GenerationBoundaryTests(unittest.TestCase):
    def test_only_llm_module_imports_agno(self) -> None:
        offenders = []
        for path in ROOT.glob("*.py"):
            if path.name == "llm.py":
                continue
            text = path.read_text(encoding="utf-8")
            if "import agno" in text or "from agno" in text:
                offenders.append(path.name)
        self.assertEqual(offenders, [])

    def test_generation_modules_do_not_import_qdrant(self) -> None:
        offenders = []
        for path in ROOT.glob("*.py"):
            text = path.read_text(encoding="utf-8")
            if "qdrant" in text.lower():
                offenders.append(path.name)
        self.assertEqual(offenders, [])

    def test_generation_modules_have_no_tenant_or_host_branches(self) -> None:
        banned = ("zerodha", "kite", "support.zerodha")
        offenders = []
        for path in ROOT.glob("*.py"):
            lowered = path.read_text(encoding="utf-8").lower()
            if any(token in lowered for token in banned):
                offenders.append(path.name)
        self.assertEqual(offenders, [])


if __name__ == "__main__":
    unittest.main()
