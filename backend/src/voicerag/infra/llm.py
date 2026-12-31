"""Resolved model construction and usage shared by the router and generator."""
from voicerag.core.config import GenerationConfig, require_generation_runtime, load_generation_config


def build_model(config: GenerationConfig, api_key: str):
    """Build an agno model from the resolved generation task."""
    if config.client == "gemini":
        from agno.models.google import Gemini

        return Gemini(
            id=config.model_id or "not-provided",
            api_key=api_key,
            temperature=config.temperature,
            max_output_tokens=config.max_tokens,
        )
    from agno.models.openai.like import OpenAILike

    return OpenAILike(
        id=config.model_id or "not-provided",
        api_key=api_key,
        base_url=config.base_url,
        temperature=None if config.reasoning_effort else config.temperature,
        reasoning_effort=config.reasoning_effort,
        **({"max_completion_tokens": config.max_tokens} if config.reasoning_effort else {"max_tokens": config.max_tokens}),
    )


def task_model(task: str):
    config, key = require_generation_runtime(load_generation_config(task))
    if task == "agent" and config.provider == "openai":
        from agno.models.openai.responses import OpenAIResponses

        return OpenAIResponses(
            id=config.model_id, api_key=key, base_url=config.base_url,
            max_output_tokens=config.max_tokens, reasoning_effort=config.reasoning_effort,
            parallel_tool_calls=False, store=False, max_retries=config.max_retries,
            timeout=config.timeout_seconds,
        )
    return build_model(config, key)


def record_usage(result, usage) -> None:
    if usage and result.metrics:
        usage(result.metrics)
