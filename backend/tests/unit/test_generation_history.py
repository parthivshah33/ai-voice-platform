"""Caller-owned turn history."""
import unittest

from voicerag.core.models import Turn
from voicerag.generation.history import trim_history, turns_to_messages


class HistoryTests(unittest.TestCase):
    def test_trim_history_keeps_the_last_configured_turns(self) -> None:
        history = [
            Turn(role="user", text="one"),
            Turn(role="assistant", text="two"),
            Turn(role="user", text="three"),
            Turn(role="assistant", text="four"),
            Turn(role="user", text="five"),
        ]
        trimmed = trim_history(history, 4)
        self.assertEqual([turn.text for turn in trimmed], ["two", "three", "four", "five"])

    def test_turns_to_messages_keeps_role_and_text(self) -> None:
        messages = turns_to_messages([Turn(role="user", text="hello")])
        self.assertEqual(messages, [{"role": "user", "content": "hello"}])


if __name__ == "__main__":
    unittest.main()
