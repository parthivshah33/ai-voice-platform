"""Shared guards for caller text, search arguments and spoken output."""
import re
import unicodedata


def blocked(text: str, rules: dict) -> bool:
    normalized = " ".join(unicodedata.normalize("NFKC", text).casefold().split())
    return (
        len(text) > rules["input_limit"]
        or any(p in normalized for p in rules["blocked_phrases"])
        or bool(re.search(rules["output_pattern"], normalized))
    )


def preserves_intent(original: str, rewrite: str) -> bool:
    """Conservatively retain names, numbers, qualifiers and negations."""
    def terms(text):
        return set(re.findall(r"[\w']+", text.casefold())) - {
            "a", "an", "and", "the", "it", "that", "i", "what", "if", "how",
            "about", "can", "you", "is", "for", "does", "do", "this", "my", "me",
        }

    wanted = terms(original)
    actual = terms(rewrite)
    negations = {"never", "no", "not", "without", "except"}
    if not rewrite.strip() or not wanted <= actual or (wanted & negations) != (actual & negations):
        return False
    numbers = r"\d+(?:[.,]\d+)*"
    return re.findall(numbers, original) == re.findall(numbers, rewrite)
