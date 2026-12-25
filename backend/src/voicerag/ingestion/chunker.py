"""Heading-then-token chunking. Ported from notebooks/zerodha_chunking.ipynb v2.1."""
from __future__ import annotations

import hashlib
import re

import tiktoken
from langchain_text_splitters import MarkdownHeaderTextSplitter, RecursiveCharacterTextSplitter

from voicerag.core.config import IngestionConfig
from voicerag.ingestion.cleaner import clean_markdown, get_markdown


def _token_counter(encoding_name: str):
    encoder = tiktoken.get_encoding(encoding_name)

    def n_tokens(text: str) -> int:
        return len(encoder.encode(text))

    return n_tokens


def build_context(title: str, headings: dict) -> str:
    """Join title and headings into a breadcrumb, skipping repeats."""
    parts = [title] + [headings.get(key, "") for key in ("h1", "h2", "h3")]
    seen: set[str] = set()
    out: list[str] = []
    for part in parts:
        part = (part or "").strip()
        if part and part.lower() not in seen:
            seen.add(part.lower())
            out.append(part)
    return " > ".join(out)


def canonical_url(url: str) -> str:
    """Treat http and https copies of the same page as one URL."""
    return url.replace("http://", "https://", 1)


def normalize_text(text: str) -> str:
    """Lowercase and collapse whitespace for per-URL dedup."""
    return re.sub(r"\s+", " ", text.lower()).strip()


def chunk_page(
    page: dict,
    tenant_id: str,
    config: IngestionConfig,
    variant: str | None = None,
) -> list[dict]:
    """Split one crawled page into chunk records."""
    text = clean_markdown(get_markdown(page, config, variant=variant))
    if not text:
        return []
    title = (page.get("title") or "").strip()
    n_tokens = _token_counter(config.tokenizer)
    header_splitter = MarkdownHeaderTextSplitter(
        headers_to_split_on=[("#", "h1"), ("##", "h2"), ("###", "h3")],
        strip_headers=False,
    )
    token_splitter = RecursiveCharacterTextSplitter.from_tiktoken_encoder(
        encoding_name=config.tokenizer,
        chunk_size=config.chunk_tokens,
        chunk_overlap=config.chunk_overlap,
        separators=["\n\n", "\n", ". ", " "],
    )
    sections = header_splitter.split_text(text)

    merged: list[tuple[str, dict]] = []
    buf_text, buf_meta = "", None
    for section in sections:
        if buf_meta is None:
            buf_text, buf_meta = section.page_content, section.metadata
        else:
            buf_text += "\n\n" + section.page_content
        if n_tokens(buf_text) >= config.merge_below:
            merged.append((buf_text, buf_meta))
            buf_text, buf_meta = "", None
    if buf_meta is not None:
        merged.append((buf_text, buf_meta))

    chunks: list[dict] = []
    for body, meta in merged:
        pieces = [body] if n_tokens(body) <= config.chunk_tokens else token_splitter.split_text(body)
        for piece in pieces:
            piece = piece.strip()
            tokens = n_tokens(piece)
            if tokens < config.min_chunk_tokens:
                continue
            chunks.append(
                {
                    "tenant_id": tenant_id,
                    "source_type": config.source_type,
                    "url": page["url"],
                    "title": title,
                    "headings": meta,
                    "context": build_context(title, meta),
                    "text": piece,
                    "tokens": tokens,
                }
            )

    for index, chunk in enumerate(chunks):
        chunk["chunk_index"] = index
        chunk["chunk_id"] = hashlib.sha1(
            f"{tenant_id}|{chunk['url']}|{chunk['text']}".encode()
        ).hexdigest()[:16]
    return chunks


def chunk_pages(
    pages: list[dict],
    tenant_id: str,
    config: IngestionConfig,
    variant: str | None = None,
) -> list[dict]:
    """Chunk every page, collapsing http copies and per-URL duplicate text."""
    all_chunks: list[dict] = []
    seen_hashes: set[str] = set()
    seen_canonical: set[str] = set()
    for page in sorted(pages, key=lambda item: (item["url"].startswith("http://"), item["url"])):
        canon = canonical_url(page["url"])
        if canon in seen_canonical:
            continue
        page_chunks = chunk_page(page, tenant_id, config, variant=variant)
        if not page_chunks:
            continue
        seen_canonical.add(canon)
        for chunk in page_chunks:
            digest = hashlib.sha1(f"{canon}|{normalize_text(chunk['text'])}".encode()).hexdigest()
            if digest in seen_hashes:
                continue
            seen_hashes.add(digest)
            all_chunks.append(chunk)
    return all_chunks
