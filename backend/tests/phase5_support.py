"""Temporary config folder and safe-URL stub shared by the Phase 5 tests."""
import shutil
import tempfile
from pathlib import Path
from unittest.mock import patch
from urllib.parse import urlsplit

from voicerag.core.paths import config_dir

_BLOCKED = {"localhost", "127.0.0.1", "169.254.169.254", "10.0.0.5"}


def fake_is_safe_url(url: str) -> bool:
    """Offline stand-in for the DNS-resolving check."""
    parts = urlsplit(url)
    return parts.scheme in {"http", "https"} and bool(parts.hostname) and parts.hostname not in _BLOCKED


def use_temp_config(case) -> Path:
    """Copy backend/config to a temp folder for one test and point the loaders at it."""
    temp = tempfile.TemporaryDirectory()
    case.addCleanup(temp.cleanup)
    target = Path(temp.name) / "config"
    shutil.copytree(config_dir(), target)
    for patcher in (
        patch("voicerag.core.config.config_dir", return_value=target),
        patch("voicerag.ingestion.urls.is_safe_url", fake_is_safe_url),
    ):
        patcher.start()
        case.addCleanup(patcher.stop)
    return target
