"""Opt-in collectors use synthetic records exclusively in these unit tests."""
import unittest
from unittest.mock import patch

from evals.generation.stages import collect_stage
from evals.golden_loader import GoldenRecord
from evals.run_eval import main
from voicerag.rag.pipeline import RagSession
from voicerag.rag.snapshot import SavedContext
from backend.tests.unit.test_generation_answer import _result


class ComponentChecks(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.result = _result(confident=True)
        self.golden = GoldenRecord(golden_id="fake", tenant_id="zerodha", input=self.result.query,
                                   split="dev", answerable=True)

    async def test_generator_is_isolated(self):
        saved = SavedContext(tenant_id=self.golden.tenant_id, golden_id="fake", question=self.golden.input,
                             result=self.result)
        async def stream(*args):
            yield "A grounded "
            yield "answer."

        with patch.object(RagSession, "search", side_effect=AssertionError("Unexpected retrieval")), patch.object(
            RagSession, "answer", side_effect=stream
        ) as answer:
            item = await collect_stage(self.golden, "generator", {"fake": saved})
        answer.assert_called_once_with(self.golden.input, self.result)
        self.assertEqual(item["answer"], "A grounded answer.")

    def test_invalid_flags_exit_before_initialization(self):
        for args in [["--stage", "generator"], ["--stage", "retrieval", "--contexts", "fake"]]:
            with self.assertRaises(SystemExit) as cm:
                main(args)
            self.assertEqual(cm.exception.code, 2)
