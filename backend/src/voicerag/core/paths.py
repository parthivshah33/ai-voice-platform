"""Locate the repository root and config files."""
from pathlib import Path


def repo_root() -> Path:
    """Return the repository root that contains `backend/config`."""
    here = Path(__file__).resolve()
    for parent in here.parents:
        if (parent / "backend" / "config").is_dir():
            return parent
    raise FileNotFoundError("Could not find repository root with backend/config")


def config_dir() -> Path:
    """Return `backend/config`."""
    return repo_root() / "backend" / "config"
