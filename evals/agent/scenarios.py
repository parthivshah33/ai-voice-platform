"""Explicitly requested multi-turn route checks, isolated by scenario."""
import json
from pathlib import Path

from evals.generation.stages import collect_stage
from evals.golden_loader import GoldenRecord
from evals.results import new_run_id, write_run_bundle
from voicerag.agent.conversation import Conversation
from voicerag.core.config import load_tenant_config
from voicerag.rag.pipeline import RagSession


async def run_scenarios(tenant_id: str, *, factory=Conversation):
    rag = RagSession(load_tenant_config(tenant_id))
    rows = []
    path = Path(__file__).with_name("scenarios.jsonl")
    for line in path.read_text(encoding="utf8").splitlines():
        case = json.loads(line)
        call = factory(rag)
        try:
            for n, (question, expected) in enumerate(case["turns"]):
                record = GoldenRecord(golden_id=f"{case['id']}-{n}", tenant_id=tenant_id,
                                      input=question, answerable=True, split="scenarios")
                row = await collect_stage(record, "agent", {}, False, call)
                details = row["details"]
                ok = expected == details["route"] and details["outcome"] not in {"failed", "timeout"}
                if expected == "replay":
                    ok = ok and details["searches"] == details["generations"] == 0 and bool(details["source_ids"])
                rows.append({"id": record.golden_id, "expected": expected, "passed": ok, **details})
        finally:
            await call.close()
    summary = {"total": len(rows), "passed": sum(row["passed"] for row in rows)}
    directory = write_run_bundle(new_run_id("agent-scenarios"), {"tenant": tenant_id}, summary, rows)
    print(directory, summary)
    return int(summary["total"] != summary["passed"])
