"""Clean crawled markdown before chunking. Ported from notebooks/zerodha_chunking.ipynb."""
from __future__ import annotations

import re

from voicerag.core.config import IngestionConfig

LINK_LINE = re.compile(r"^\s*(?:[\*\-]|\d+\.)?\s*\[[^\]]*\]\([^)]*\)\s*$")


def page_section(url: str) -> str:
    """Return support, varsity, or main for a Zerodha URL."""
    if "support.zerodha.com" in url:
        return "support"
    if "/varsity" in url:
        return "varsity"
    return "main"


def _cut_at_first(text: str, patterns: list[str]) -> str:
    cuts = [match.start() for match in (re.search(pattern, text, re.M) for pattern in patterns) if match]
    return text[: min(cuts)] if cuts else text


def _strip_support(raw: str) -> str:
    match = re.search(r"^#{1,2} ", raw, re.M)
    if match:
        body = raw[match.start() :]
    else:
        lines = raw.split("\n")
        last_nav = -1
        for index, line in enumerate(lines):
            if "support.zerodha.com/category/" in line and LINK_LINE.match(line):
                last_nav = index
            elif last_nav >= 0 and line.strip() and not LINK_LINE.match(line) and index > last_nav + 3:
                break
        body = "\n".join(lines[last_nav + 1 :]) if last_nav >= 0 else raw
    return _cut_at_first(
        body,
        [
            r"^Related articles\s*$",
            r"^Still need help\?\s*$",
            r"^Open tickets\s*$",
            r"^\s*\*\s*To create a ticket, select a relevant topic",
            r"^Quick links\s*$",
        ],
    )


def _strip_comments(body: str) -> str:
    return _cut_at_first(
        body,
        [
            r"^\s*\[\d[\d,]*\]\([^)]*#comments\)",
            r"^#{1,4}\s*Leave a Reply",
            r"^#\s*Recent comments",
            r"^\s*\[\s*\u2190\s*Previous\s*\]\(",
        ],
    )


def extract_main_content(raw: str, url: str) -> str:
    """Remove site chrome from crawled markdown while keeping the page content."""
    if page_section(url) == "support":
        body = _strip_support(raw)
    else:
        body = _strip_comments(raw)
        body = re.sub(r"(?m)^\[Skip to main content\]\([^)]*\)\s*$", "", body)
    return body.strip()


def get_markdown(page: dict, config: IngestionConfig, variant: str | None = None) -> str:
    """Pick the first non-empty markdown field and strip site chrome."""
    fields = [variant] if variant else list(config.markdown_fields)
    if variant and variant not in config.markdown_fields:
        fields = [variant, *config.markdown_fields]
    for field in fields:
        value = page.get(field)
        if value and str(value).strip():
            return extract_main_content(str(value), page.get("url", ""))
    return ""


def clean_markdown(text: str) -> str:
    """Drop images, unwrap links, and normalise blank lines."""
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", text)
    text = re.sub(r"\[([^\]]+)\]\((?:[^)]*)\)", r"\1", text)
    text = re.sub(r"<[^>]+>", "", text)
    text = re.sub(r"[ \t]+\n", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()
