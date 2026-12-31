"""Argv helpers for the local Pipecat runner."""

DEFAULT_WIDGET_ORIGINS = (
    "http://localhost:3000",
    "http://127.0.0.1:3000",
)


def default_allowed_origins() -> list[str]:
    """Return the local widget origins used when the CLI omits --allowed-origins."""
    return list(DEFAULT_WIDGET_ORIGINS)


def pipecat_argv(script: str, port: int, allowed_origins: list[str] | None = None) -> list[str]:
    """Build Pipecat runner argv. Keep the development bind on loopback."""
    argv = [script, "--host", "localhost", "--port", str(port), "-t", "webrtc"]
    origins = default_allowed_origins() if allowed_origins is None else list(allowed_origins)
    if origins:
        argv.append("--allowed-origins")
        argv.extend(origins)
    return argv
