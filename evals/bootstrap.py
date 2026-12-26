"""Put the repo root and backend package on sys.path for eval CLIs."""
from __future__ import annotations

import sys
from pathlib import Path


def repo_root() -> Path:
    """Return the repository root that contains `backend/config`."""
    here = Path(__file__).resolve()
    for parent in here.parents:
        if (parent / "backend" / "config").is_dir():
            return parent
    raise FileNotFoundError("Could not find repository root with backend/config")


def ensure_import_paths() -> Path:
    """Allow `python -m evals.run_eval` from the repository root."""
    root = repo_root()
    backend_src = root / "backend" / "src"
    for path in (str(root), str(backend_src)):
        if path not in sys.path:
            sys.path.insert(0, path)
    return root
