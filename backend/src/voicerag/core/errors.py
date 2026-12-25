"""Shared application errors."""


class VoiceragError(Exception):
    """Base error for the voicerag package."""


class ConfigError(VoiceragError):
    """Raised when config or environment is missing or invalid."""


class UnsafeUrlError(VoiceragError):
    """Raised when a crawl URL is blocked."""
