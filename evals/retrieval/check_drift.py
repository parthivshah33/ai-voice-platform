"""Check mapped golden quotes against the crawl markdown."""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

from evals.bootstrap import ensure_import_paths, repo_root

ensure_import_paths()

from evals.golden_loader import GoldenRecord, load_goldens, resolve_repo_path
from evals.results import new_run_id, write_json
from voicerag.core.config import load_evals_config


WHITESPACE = re.compile(r"\s+")


def normalize_text(value: str) -> str:
    """Collapse whitespace so quote checks survive wrapping."""
    return WHITESPACE.sub(" ", value).strip()


def load_crawl_pages(path: Path, markdown_field: str) -> dict[str, str]:
    """Index crawl markdown by URL."""
    pages: dict[str, str] = {}
    with path.open(encoding="utf-8") as handle:
        for line in handle:
            if not line.strip():
                continue
            row = json.loads(line)
            url = str(row.get("url") or "").rstrip("/")
            markdown = row.get(markdown_field) or row.get("markdown") or ""
            pages[url] = str(markdown)
    return pages


def quote_in_page(quote: str, markdown: str) -> bool:
    """Return True when the quote is a normalised substring of the page."""
    if not quote:
        return False
    return normalize_text(quote) in normalize_text(markdown)


def check_golden_drift(records: list[GoldenRecord], pages: dict[str, str]) -> list[dict]:
    """Return drift rows for quotes that no longer appear on the cited page."""
    findings: list[dict] = []
    for record in records:
        for statement in record.statements:
            url = (statement.url or "").rstrip("/")
            quote = statement.quote or ""
            page = pages.get(url)
            status = "ok"
            if page is None:
                status = "missing_url"
            elif not quote_in_page(quote, page):
                status = "missing_quote"
            if status != "ok":
                findings.append(
                    {
                        "golden_id": record.golden_id,
                        "url": statement.url,
                        "quote": quote,
                        "status": status,
                    }
                )
    return findings


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Check golden quotes against the crawl markdown.")
    parser.add_argument("--split", default="all", help="Golden split to check, or all")
    parser.add_argument("--crawl", default=None, help="Override evals.yaml golden.crawl_path")
    return parser


def main(argv: list[str] | None = None) -> None:
    args = build_parser().parse_args(argv)
    config = load_evals_config()
    crawl_path = resolve_repo_path(args.crawl or config.golden.crawl_path)
    if not crawl_path.exists():
        raise FileNotFoundError(
            f"Crawl file not found: {crawl_path}. Drift checks need the eval corpus crawl."
        )
    records = load_goldens(config, split=args.split)
    pages = load_crawl_pages(crawl_path, config.golden.crawl_markdown_field)
    findings = check_golden_drift(records, pages)
    run_id = new_run_id("drift")
    report = {
        "run_id": run_id,
        "crawl_path": str(crawl_path),
        "checked": len(records),
        "findings": findings,
        "ok": not findings,
    }
    out = repo_root() / "evals" / "results" / run_id / "drift.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    write_json(out, report)
    print(f"drift_ok={report['ok']} findings={len(findings)} report={out}")


if __name__ == "__main__":
    main()
