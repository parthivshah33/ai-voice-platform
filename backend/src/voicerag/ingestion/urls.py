"""URL normalisation and unsafe-address checks for crawling."""
from __future__ import annotations

import ipaddress
import socket
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from voicerag.core.config import IngestionConfig

TRACKING_PARAMS = {"gclid", "dclid", "fbclid", "msclkid", "mc_cid", "mc_eid"}
BLOCKED_HOSTS = {"localhost", "metadata.google.internal"}


def normalize_url(url: str, tracking_params: set[str] | None = None) -> str:
    """Drop fragments, default trailing slashes, and campaign query parameters."""
    tracking = tracking_params or TRACKING_PARAMS
    parts = urlsplit(url.strip())
    query = [
        (key, value)
        for key, value in parse_qsl(parts.query, keep_blank_values=True)
        if not key.lower().startswith("utm_") and key.lower() not in tracking
    ]
    return urlunsplit(
        (
            parts.scheme.lower(),
            parts.netloc.lower(),
            parts.path.rstrip("/") or "/",
            urlencode(query),
            "",
        )
    )


def _is_blocked_ip(value: str) -> bool:
    try:
        address = ipaddress.ip_address(value)
    except ValueError:
        return False
    return bool(
        address.is_private
        or address.is_loopback
        or address.is_link_local
        or address.is_multicast
        or address.is_reserved
        or address.is_unspecified
        or str(address) == "169.254.169.254"
    )


def _url_extension(url: str) -> str:
    path = urlsplit(url.strip()).path
    filename = path.rsplit("/", 1)[-1]
    if "." not in filename:
        return ""
    return filename.rpartition(".")[-1].lower()


def is_crawlable_url(url: str, config: IngestionConfig) -> bool:
    """Return True when a discovered URL looks like an HTML page worth fetching."""
    parts = urlsplit(url.strip())
    if parts.scheme not in {"http", "https"}:
        return False
    extension = _url_extension(url)
    skip_extensions = {item.lower().lstrip(".") for item in config.skip_extensions}
    if extension and extension in skip_extensions:
        return False
    skip_segments = {item.lower() for item in config.skip_path_segments}
    segments = [segment.lower() for segment in parts.path.split("/") if segment]
    if any(segment in skip_segments for segment in segments):
        return False
    skip_query = {item.lower() for item in config.skip_query_params}
    query_keys = {key.lower() for key, _value in parse_qsl(parts.query, keep_blank_values=True)}
    if query_keys & skip_query:
        return False
    return True


def is_safe_url(url: str) -> bool:
    """Return False for localhost, private, link-local, and metadata addresses."""
    parts = urlsplit(url.strip())
    if parts.scheme not in {"http", "https"}:
        return False
    host = (parts.hostname or "").strip("[]").lower()
    if not host or host in BLOCKED_HOSTS or host.endswith(".localhost"):
        return False
    if _is_blocked_ip(host):
        return False
    try:
        resolved = socket.getaddrinfo(host, None)
    except socket.gaierror:
        return False
    for item in resolved:
        ip_value = item[4][0]
        if _is_blocked_ip(ip_value):
            return False
    return True
