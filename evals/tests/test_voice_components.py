"""Opt-in collectors use synthetic records exclusively in these unit tests."""
import unittest
from unittest.mock import AsyncMock, patch

from evals.agent.scenarios import run_scenarios
from evals.generation.stages import collect_stage
from evals.golden_loader import GoldenRecord
from evals.run_eval import main
from voicerag.agent.conversation import Conversation
from voicerag.agent.runtime import Action
from voicerag.core.config import load_tenant_config
from voicerag.rag.pipeline import RagSession
from voicerag.rag.snapshot import SavedContext
from backend.tests.unit.test_generation_answer import _result


class ComponentChecks(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.result = _result(confident=True)
        self.golden = GoldenRecord(golden_id="fake", tenant_id="zerodha", input=self.result.query,
                                   split="dev", answerable=True)
        self.rag = RagSession(load_tenant_config(self.golden.tenant_id))

    async def test_generator_is_isolated(self):
        saved = SavedContext(tenant_id=self.golden.tenant_id, golden_id="fake", question=self.golden.input,
                             result=self.result)
        with patch.object(RagSession, "search", side_effect=AssertionError("Leak")), patch.object(
            RagSession, "decide", return_value=("answered", "Approved.", ["c1"])
        ) as decision:
            item = await collect_stage(self.golden, "generator", {"fake": saved}, True)
        decision.assert_awaited_once()
        self.assertEqual(item["answer"], "Approved.")

    async def test_judge_only_receives_cited_passages(self):
        original = self.result.chunks[0]
        other = original.chunk.model_copy(update={"chunk_id": "uncited", "text": "Different evidence."})
        self.result.chunks.append(original.model_copy(update={"chunk": other}))
        saved = SavedContext(tenant_id=self.golden.tenant_id, golden_id="fake", question=self.golden.input,
                             result=self.result)
        with patch.object(RagSession, "decide", return_value=("answered", "A fact.", ["c1"])):
            item = await collect_stage(self.golden, "generator", {"fake": saved}, True)
        self.assertEqual(len(self.result.chunks), 2)
        self.assertEqual([hit.chunk.chunk_id for hit in item["result"].chunks], ["c1"])
        self.assertFalse(item["details"]["grounding_failure"])

    async def test_direct_has_no_fake_evidence(self):
        router = AsyncMock(return_value=Action("direct", kind="greet"))
        call = Conversation(self.rag, router)
        self.addAsyncCleanup(call.close)
        result = await collect_stage(self.golden, "agent", {}, False, call)
        self.assertIsNone(result["result"])
        self.assertFalse(result["details"]["evidence_present"])
        self.assertEqual(result["details"]["outcome"], "direct")
        self.assertEqual(result["details"]["searches"], 0)

    async def test_scenarios_with_fake_router(self):
        def factory(rag):
            async def router(tenant, text, history, *args):
                if "slow" in text:
                    return Action("replay", pace="slow")
                if "Kite" in text:
                    return Action("search", question=text)
                return Action("direct", kind="greet")

            session = RagSession(rag.tenant, retrieve_fn=AsyncMock(return_value=self.result),
                                 decide_fn=AsyncMock(return_value=("answered", "A fact.", ["c1"])))
            return Conversation(session, router)

        with patch("evals.agent.scenarios.write_run_bundle") as bundle:
            code = await run_scenarios("zerodha", factory=factory)
        self.assertEqual(code, 0)
        self.assertGreater(bundle.call_args.args[2]["total"], 2)

    def test_invalid_flags_exit_before_initialization(self):
        for args in [["--stage", "generator"], ["--stage", "retrieval", "--contexts", "fake"],
                     ["--stage", "agent", "--scenarios"], ["--stage", "full", "--common-rules"]]:
            with self.assertRaises(SystemExit) as cm:
                main(args)
            self.assertEqual(cm.exception.code, 2)
