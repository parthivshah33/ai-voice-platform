"""Shared guards for caller text, search arguments and spoken output."""
import re
import unicodedata

from voicerag.core.config import GuardrailsConfig


def normalize(text: str) -> str:
    """Normalize compatibility characters and spacing before applying rules."""
    return " ".join(unicodedata.normalize("NFKC", text).casefold().split())


def blocked(text: str, rules: GuardrailsConfig) -> bool:
    normalized = normalize(text)
    return (
        len(text) > rules.input_limit
        or any(p in normalized for p in rules.blocked_phrases)
        or bool(re.search(rules.output_pattern, normalized))
    )
