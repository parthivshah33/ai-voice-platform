"""Versioned portable retrieval records. Loading never contacts the index."""
import hashlib
from pathlib import Path

from pydantic import BaseModel

from voicerag.core.models import RetrievalResult
from voicerag.generation.answer import validate_context


class SavedContext(BaseModel):
    tenant_id: str
    golden_id: str
    question: str
    result: RetrievalResult


class Snapshot(BaseModel):
    version: int = 1
    split: str
    embedding: dict
    retrieval: dict
    corpus_sha256: str
    selected_ids: list[str]
    records: list[SavedContext]

    def index(self):
        indexed = {}
        for row in self.records:
            validate_context(row.tenant_id, row.result)
            if row.question != row.result.query or row.golden_id in indexed:
                raise ValueError("Duplicate or mismatched snapshot question")
            indexed[row.golden_id] = row
        if list(indexed) != self.selected_ids or self.version != 1:
            raise ValueError("Invalid snapshot version or selection")
        return indexed

    def lookup(self, tenant_id: str, question: str, golden_id=None):
        rows = self.index()
        matches = [row for row in rows.values() if row.tenant_id == tenant_id and row.question == question
                   and (golden_id is None or golden_id == row.golden_id)]
        if len(matches) != 1:
            raise ValueError("Expected exactly one saved question for this tenant")
        return matches[0].result


def read_snapshot(path: Path) -> tuple[Snapshot, str]:
    data = path.read_bytes()
    snapshot = Snapshot.model_validate_json(data)
    snapshot.index()
    return snapshot, hashlib.sha256(data).hexdigest()
