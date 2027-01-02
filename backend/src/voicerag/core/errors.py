"""Shared application errors."""


class VoiceragError(Exception):
    """Base error for the voicerag package."""


class ConfigError(VoiceragError):
    """Raised when config or environment is missing or invalid."""


class UnsafeUrlError(VoiceragError):
    """Raised when a crawl URL is blocked."""


class TenantExistsError(ConfigError):
    """Raised when a new tenant id already has a YAML file."""


class ActiveJobError(VoiceragError):
    """Raised when a tenant already has a queued or running job."""


class AccountExistsError(VoiceragError):
    """Raised when an email or tenant already has a login."""


class SourceLimitError(VoiceragError):
    """Raised when a tenant would exceed its website URL limit."""


class NoContentError(VoiceragError, RuntimeError):
    """Raised when a crawl yields no text to index."""
