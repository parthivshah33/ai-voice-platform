"""Chunker behaviour ported from notebooks/zerodha_chunking.ipynb."""
import unittest

from voicerag.core.config import load_ingestion_config
from voicerag.ingestion.chunker import chunk_page, chunk_pages


def _page(url: str, markdown: str, title: str = "Title") -> dict:
    return {
        "url": url,
        "title": title,
        "raw_markdown": markdown,
        "fit_markdown": "",
    }


class ChunkerTests(unittest.TestCase):
    def setUp(self) -> None:
        self.config = load_ingestion_config()

    def test_heading_split_keeps_each_topic_in_its_own_chunk_when_large_enough(self) -> None:
        body = " ".join(["alpha"] * 160)
        other = " ".join(["beta"] * 160)
        markdown = f"# First topic\n\n{body}\n\n# Second topic\n\n{other}\n"
        chunks = chunk_page(_page("https://zerodha.com/page", markdown), "zerodha", self.config)
        headings = [chunk["headings"].get("h1") for chunk in chunks]
        self.assertIn("First topic", headings)
        self.assertIn("Second topic", headings)
        first = next(chunk for chunk in chunks if chunk["headings"].get("h1") == "First topic")
        second = next(chunk for chunk in chunks if chunk["headings"].get("h1") == "Second topic")
        self.assertIn("alpha", first["text"])
        self.assertNotIn("beta", first["text"])
        self.assertIn("beta", second["text"])

    def test_tiny_sections_merge_forward(self) -> None:
        markdown = (
            "# Account\n\nShort one.\n\n"
            "## Details\n\n"
            + " ".join(["detail"] * 90)
            + "\n"
        )
        chunks = chunk_page(_page("https://support.zerodha.com/article", markdown), "zerodha", self.config)
        self.assertEqual(len(chunks), 1)
        self.assertIn("Short one.", chunks[0]["text"])
        self.assertIn("detail", chunks[0]["text"])
        self.assertEqual(chunks[0]["headings"].get("h1"), "Account")

    def test_long_section_splits_on_token_limit(self) -> None:
        markdown = "# Fees\n\n" + " ".join(["charge"] * 900)
        chunks = chunk_page(_page("https://zerodha.com/charges", markdown), "zerodha", self.config)
        self.assertGreater(len(chunks), 1)
        self.assertTrue(all(chunk["tokens"] <= self.config.chunk_tokens for chunk in chunks))
        self.assertTrue(all(chunk["tokens"] >= self.config.min_chunk_tokens for chunk in chunks))

    def test_http_copy_collapses_but_distinct_urls_keep_shared_text(self) -> None:
        shared = "# Charges\n\n" + " ".join(["brokerage"] * 80) + "\n\n| Plan | Fee |\n| --- | --- |\n| AMC | 75 + 18% GST |\n"
        pages = [
            _page("http://support.zerodha.com/trust", shared, "Trust"),
            _page("https://support.zerodha.com/trust", shared, "Trust"),
            _page("https://support.zerodha.com/partnership", shared, "Partnership"),
        ]
        chunks = chunk_pages(pages, "zerodha", self.config)
        urls = {chunk["url"] for chunk in chunks}
        self.assertEqual(urls, {"https://support.zerodha.com/trust", "https://support.zerodha.com/partnership"})
        self.assertTrue(any("75 + 18% GST" in chunk["text"] for chunk in chunks if "trust" in chunk["url"]))
        self.assertTrue(any("75 + 18% GST" in chunk["text"] for chunk in chunks if "partnership" in chunk["url"]))


if __name__ == "__main__":
    unittest.main()
