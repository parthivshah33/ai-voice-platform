"""Freeze retrieved context to a new file on an explicit owner request."""
import argparse
import asyncio
import hashlib
from pathlib import Path

from evals.bootstrap import ensure_import_paths

ensure_import_paths()

from evals.golden_loader import load_goldens, resolve_repo_path
from evals.results import new_run_id
from voicerag.core.config import load_embedding_config, load_evals_config, load_retrieval_config
from evals.bootstrap import repo_root
from voicerag.rag.snapshot import SavedContext, Snapshot
from voicerag.retrieval.retrieve import retrieve


async def capture(split: str, path: Path):
    settings = load_evals_config()
    records = load_goldens(settings, split=split)
    if not records:
        raise ValueError("No questions for that split")
    rows = []
    for row in records:
        rows.append(SavedContext(
            tenant_id=row.tenant_id, golden_id=row.golden_id, question=row.input,
            result=await retrieve(row.tenant_id, row.input),
        ))
    corpus = resolve_repo_path(settings.golden.crawl_path)
    snapshot = Snapshot(
        split=split, selected_ids=[row.golden_id for row in rows], records=rows,
        embedding=load_embedding_config().model_dump(), retrieval=load_retrieval_config().model_dump(),
        corpus_sha256=hashlib.sha256(corpus.read_bytes()).hexdigest(),
    )
    snapshot.index()
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf8") as handle:
        handle.write(snapshot.model_dump_json())
    print(path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--split", required=True)
    parser.add_argument("--output", type=Path)
    options = parser.parse_args()
    destination = options.output or repo_root() / "data/evals/contexts" / (new_run_id("snapshot") + ".json")
    if destination.exists():
        parser.error("Choose a new snapshot path")
    asyncio.run(capture(options.split, destination))
