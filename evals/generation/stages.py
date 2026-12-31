"""Opt-in answer paths for the shared generation report."""
import hashlib
import time
from pathlib import Path

from evals.deepeval_adapter import retrieval_context_from_result
from evals.golden_loader import resolve_repo_path
from voicerag.core.config import load_tenant_config
from voicerag.core.speakable import speakable_text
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


async def collect_stage(record, stage, contexts):
    """Stream the baseline answer over saved generator inputs or a live RAG search."""
    question = record.input
    rag = RagSession(tenant=load_tenant_config(record.tenant_id))
    started = time.perf_counter()
    first = None
    result = contexts[record.golden_id].result if stage == "generator" else await rag.search(question)
    skipped = not result.is_confident
    parts = []
    async for piece in rag.answer(question, result):
        if first is None:
            first = (time.perf_counter() - started) * 1000
        parts.append(piece)
    answer = speakable_text("".join(parts))
    return {
        "result": result, "answer": answer, "llm_skipped": skipped,
        "answer_length": len(answer), "ttft_ms": first,
        "latency_ms": (time.perf_counter() - started) * 1000,
        "retrieval_context": retrieval_context_from_result(result),
    }
