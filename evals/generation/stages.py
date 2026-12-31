"""Opt-in answer paths for the shared generation report."""
import hashlib
import json
import time
from pathlib import Path

from evals.deepeval_adapter import retrieval_context_from_result
from evals.golden_loader import resolve_repo_path
from voicerag.agent.conversation import Conversation
from voicerag.core.config import component_settings, load_generation_config, load_tenant_config
from voicerag.generation.decision import INSTRUCTIONS, Decision
from voicerag.generation.speakable import speakable_text
from voicerag.rag.pipeline import RagSession
from voicerag.rag.snapshot import read_snapshot


def validate_snapshot(path, split, records, config):
    snapshot, digest = read_snapshot(Path(path))
    index = snapshot.index()
    corpus = resolve_repo_path(config.golden.crawl_path)
    if split != snapshot.split or hashlib.sha256(corpus.read_bytes()).hexdigest() != snapshot.corpus_sha256:
        raise ValueError("Snapshot split or corpus mismatch")
    for record in records:
        row = index.get(record.golden_id)
        if not row or row.tenant_id != record.tenant_id or row.question != record.input:
            raise ValueError("Snapshot does not match selected questions")
    return snapshot, digest, index


def decision_hash():
    contract = [INSTRUCTIONS, component_settings("guardrails"), Decision.model_json_schema()]
    return hashlib.sha256(json.dumps(contract, sort_keys=True).encode()).hexdigest()


async def collect_stage(record, stage, contexts, common_rules, conversation=None):
    """Collect only the requested components. Agent starts fresh for each golden."""
    question = record.input
    rag = conversation.rag if conversation else RagSession(load_tenant_config(record.tenant_id))
    if rag.tenant.tenant_id != record.tenant_id:
        raise ValueError("Scenario changed tenants")
    extra = {}
    started = time.perf_counter()
    first = None
    if stage == "agent":
        call = conversation or Conversation(rag)
        try:
            turn = await call.chat(question)
            answer = turn.reply
            result = turn.result
            first = turn.timings.get("first_segment")
            skipped = not turn.generations
            extra = {
                "route": turn.route, "outcome": turn.outcome, "attempts": turn.attempts,
                "router_ran": turn.ran_router, "searches": turn.searches, "generations": turn.generations,
                "source_ids": turn.sources, "usage": turn.usage, "rewritten_question": turn.rewritten,
                "fallback": turn.fallback, "timings": turn.timings,
                "evidence_present": bool(turn.sources),
                "grounding_failure": turn.outcome == "answered" and not turn.sources,
            }
        finally:
            if conversation is None:
                await call.close()
    else:
        result = contexts[record.golden_id].result if stage == "generator" else await rag.search(question)
        skipped = not result.is_confident
        if common_rules:
            outcome, text, ids = await rag.decide(question, result)
            answer = text or load_generation_config().refusal_text
            extra = {"outcome": outcome, "source_ids": ids}
            first = (time.perf_counter() - started) * 1000
        else:
            parts = []
            async for piece in rag.answer(question, result):
                if first is None:
                    first = (time.perf_counter() - started) * 1000
                parts.append(piece)
            answer = speakable_text("".join(parts))
    if result is not None and extra.get("outcome") == "answered":
        # Restrict the judge to cited passages while preserving the caller's evidence.
        cited = set(extra["source_ids"])
        chunks = [hit for hit in result.chunks if hit.chunk.chunk_id in cited]
        extra["grounding_failure"] = not cited or cited != {hit.chunk.chunk_id for hit in chunks}
        result = result.model_copy(update={"chunks": chunks})
    return {
        "result": result, "answer": answer, "llm_skipped": skipped,
        "answer_length": len(answer), "ttft_ms": first,
        "latency_ms": (time.perf_counter() - started) * 1000,
        "retrieval_context": retrieval_context_from_result(result) if result else [],
        "details": extra,
    }
