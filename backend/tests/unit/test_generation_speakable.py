"""Speakable cleanup for streamed answers."""
import unittest

from voicerag.generation.speakable import SpeakableBuffer, speakable_delta, speakable_text


class SpeakableTests(unittest.TestCase):
    def test_speakable_text_strips_markdown_and_urls(self) -> None:
        raw = "See **brokerage** at https://zerodha.com/charges and `free` delivery."
        cleaned = speakable_text(raw)
        self.assertNotIn("**", cleaned)
        self.assertNotIn("`", cleaned)
        self.assertNotIn("https://", cleaned)
        self.assertIn("brokerage", cleaned)
        self.assertIn("delivery", cleaned)

    def test_speakable_delta_strips_markers_without_collapsing_spaces(self) -> None:
        self.assertEqual(speakable_delta("Equity **delivery** "), "Equity delivery ")

    def test_buffer_holds_a_url_split_across_chunks(self) -> None:
        buffer = SpeakableBuffer()
        first = buffer.push("See https://")
        second = buffer.push("zerodha.com/charges for fees.")
        tail = buffer.flush()
        text = first + second + tail
        self.assertNotIn("https://", text)
        self.assertNotIn("zerodha.com", text)
        self.assertIn("fees", text)

    def test_buffer_holds_a_markdown_link_split_across_chunks(self) -> None:
        buffer = SpeakableBuffer()
        first = buffer.push("See [charges]")
        second = buffer.push("(https://zerodha.com/charges) now.")
        tail = buffer.flush()
        text = first + second + tail
        self.assertNotIn("https://", text)
        self.assertIn("charges", text)
        self.assertIn("now", text)


if __name__ == "__main__":
    unittest.main()
