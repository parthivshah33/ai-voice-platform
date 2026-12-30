"""OpenAI DeepEval judge with explicit prompt-cache breakpoints."""
from __future__ import annotations

from typing import Any, Optional, Tuple, Union

import tiktoken
from deepeval.models import OpenAIModel
from deepeval.models.llms.openai_model import retry_openai
from deepeval.models.llms.utils import trim_and_load_json
from deepeval.models.utils import prompt_audio_tokens
from deepeval.test_case import Audio
from pydantic import BaseModel

MIN_CACHE_TOKENS = 1024
CACHE_WRITE_MULTIPLIER = 1.25
CACHE_READ_MULTIPLIER = 0.1
TOKEN_ENCODING = "o200k_base"

CASE_HEADERS = (
    "Expected Output:",
    "Expected output:",
    "Retrieval Contexts:",
    "Retrieval Context (",
    "Retrieval Context:",
    "AI Output:",
    "Test Case:",
    "Statements:",
    "Claims:",
    "Context:",
    "Input:",
    "Text:",
)


def count_tokens(text: str) -> int:
    """Count tokens with the o200k_base encoding used for cache estimates."""
    return len(tiktoken.get_encoding(TOKEN_ENCODING).encode(text or ""))


def split_metric_prompt(prompt: str) -> tuple[str, str]:
    """Split a DeepEval prompt into stable instructions and case data."""
    lines = prompt.splitlines(keepends=True)
    offset = 0
    for line in lines:
        stripped = line.lstrip()
        if stripped.lower().startswith("example"):
            offset += len(line)
            continue
        if any(stripped.startswith(header) for header in CASE_HEADERS):
            return prompt[:offset], prompt[offset:]
        offset += len(line)
    return prompt, ""


def cache_write_cost(tokens: int, reuses: int) -> float:
    """Return relative input cost for one cache write plus later reads."""
    if reuses <= 0:
        return float("inf")
    return CACHE_WRITE_MULTIPLIER * tokens + max(reuses - 1, 0) * CACHE_READ_MULTIPLIER * tokens


def padding_pays(prefix_tokens: int, padded_tokens: int, reuses: int) -> bool:
    """Return True when padding a short prefix is cheaper than leaving it uncached."""
    if reuses < 2 or prefix_tokens >= MIN_CACHE_TOKENS:
        return False
    uncached = reuses * prefix_tokens
    return cache_write_cost(padded_tokens, reuses) < uncached


def pad_stable_prefix(prefix: str) -> str:
    """Repeat the same metric instructions until the prefix can be cached."""
    padded = prefix
    while count_tokens(padded) < MIN_CACHE_TOKENS:
        padded = (
            padded
            + "\n\nThe instructions above are complete. The repeated block below is identical "
            "and does not add new rules.\n\n"
            + prefix
        )
    return padded


def expected_reuses_for_prompt(prompt: str, default_reuses: int) -> int:
    """GEval writes evaluation steps once; other metric prompts repeat per question."""
    if "generate 3-4 concise evaluation steps" in prompt:
        return 1
    return max(default_reuses, 1)


def prepare_cached_prompt(prompt: str, default_reuses: int) -> tuple[str, str, bool]:
    """Return prefix, suffix, and whether an explicit cache breakpoint should be used."""
    prefix, suffix = split_metric_prompt(prompt)
    reuses = expected_reuses_for_prompt(prompt, default_reuses)
    prefix_tokens = count_tokens(prefix)
    if reuses < 2:
        return prefix, suffix, False
    if prefix_tokens >= MIN_CACHE_TOKENS:
        return prefix, suffix, True
    padded = pad_stable_prefix(prefix)
    if padding_pays(prefix_tokens, count_tokens(padded), reuses):
        return padded, suffix, True
    return prefix, suffix, False


def usage_from_completion(completion: Any) -> dict[str, int]:
    """Read input, cache, and output token counts from an OpenAI completion."""
    usage = getattr(completion, "usage", None)
    details = getattr(usage, "prompt_tokens_details", None) if usage is not None else None
    return {
        "input_tokens": int(getattr(usage, "prompt_tokens", 0) or 0),
        "cached_tokens": int(getattr(details, "cached_tokens", 0) or 0),
        "cache_write_tokens": int(getattr(details, "cache_write_tokens", 0) or 0),
        "output_tokens": int(getattr(usage, "completion_tokens", 0) or 0),
        "calls": 1,
    }


class CachedOpenAIJudge(OpenAIModel):
    """DeepEval OpenAI judge that caches stable metric instructions."""

    def __init__(self, *, expected_reuses: int = 1, **kwargs):
        super().__init__(**kwargs)
        self.expected_reuses = max(int(expected_reuses), 1)
        self.usage_totals = {
            "input_tokens": 0,
            "cached_tokens": 0,
            "cache_write_tokens": 0,
            "output_tokens": 0,
            "calls": 0,
        }

    def _record_usage(self, completion: Any) -> None:
        row = usage_from_completion(completion)
        for key, value in row.items():
            self.usage_totals[key] = int(self.usage_totals.get(key, 0)) + value

    def _cached_messages(self, prompt: str, audio: Optional[list[Audio]]) -> tuple[list[dict[str, Any]], dict[str, Any]]:
        if audio:
            return [{"role": "user", "content": self._prompt_content(prompt, audio)}], {}
        prefix, suffix, use_cache = prepare_cached_prompt(prompt, self.expected_reuses)
        if not use_cache:
            return [{"role": "user", "content": prompt}], {"prompt_cache_options": {"mode": "explicit"}}
        messages = [
            {
                "role": "developer",
                "content": [
                    {
                        "type": "text",
                        "text": prefix,
                        "prompt_cache_breakpoint": {"mode": "explicit"},
                    }
                ],
            },
            {"role": "user", "content": suffix or "JSON:"},
        ]
        return messages, {"prompt_cache_options": {"mode": "explicit"}}

    @retry_openai
    def generate(
        self,
        prompt: str,
        schema: Optional[BaseModel] = None,
        audio: Optional[list[Audio]] = None,
    ) -> Tuple[Union[str, BaseModel], float]:
        client = self.load_model(async_mode=False)
        messages, cache_kwargs = self._cached_messages(prompt, audio)
        request_kwargs = {
            "model": self.name,
            "messages": messages,
            **self._temperature_kwargs(),
            **self.generation_kwargs,
            **cache_kwargs,
        }
        if schema and self.supports_structured_outputs() is True:
            completion = client.beta.chat.completions.parse(
                response_format=schema,
                **request_kwargs,
            )
            structured_output: BaseModel = completion.choices[0].message.parsed
            self._record_usage(completion)
            cost = self.calculate_cost(
                completion.usage.prompt_tokens,
                completion.usage.completion_tokens,
                prompt_audio_tokens(completion.usage),
            )
            self._update_llm_span_from_completion(completion, messages)
            return structured_output, cost
        if schema and self.supports_json_mode() is True:
            completion = client.beta.chat.completions.parse(
                response_format={"type": "json_object"},
                **request_kwargs,
            )
            json_output = trim_and_load_json(completion.choices[0].message.content)
            self._record_usage(completion)
            cost = self.calculate_cost(
                completion.usage.prompt_tokens,
                completion.usage.completion_tokens,
                prompt_audio_tokens(completion.usage),
            )
            self._update_llm_span_from_completion(completion, messages)
            return schema.model_validate(json_output), cost
        completion = client.chat.completions.create(**request_kwargs)
        self._record_usage(completion)
        output = completion.choices[0].message.content
        cost = self.calculate_cost(
            completion.usage.prompt_tokens,
            completion.usage.completion_tokens,
            prompt_audio_tokens(completion.usage),
        )
        self._update_llm_span_from_completion(completion, messages)
        if schema:
            return schema.model_validate(trim_and_load_json(output)), cost
        return output, cost

    @retry_openai
    async def a_generate(
        self,
        prompt: str,
        schema: Optional[BaseModel] = None,
        audio: Optional[list[Audio]] = None,
    ) -> Tuple[Union[str, BaseModel], float]:
        client = self.load_model(async_mode=True)
        messages, cache_kwargs = self._cached_messages(prompt, audio)
        request_kwargs = {
            "model": self.name,
            "messages": messages,
            **self._temperature_kwargs(),
            **self.generation_kwargs,
            **cache_kwargs,
        }
        if schema and self.supports_structured_outputs() is True:
            completion = await client.beta.chat.completions.parse(
                response_format=schema,
                **request_kwargs,
            )
            structured_output: BaseModel = completion.choices[0].message.parsed
            self._record_usage(completion)
            cost = self.calculate_cost(
                completion.usage.prompt_tokens,
                completion.usage.completion_tokens,
                prompt_audio_tokens(completion.usage),
            )
            self._update_llm_span_from_completion(completion, messages)
            return structured_output, cost
        if schema and self.supports_json_mode() is True:
            completion = await client.beta.chat.completions.parse(
                response_format={"type": "json_object"},
                **request_kwargs,
            )
            json_output = trim_and_load_json(completion.choices[0].message.content)
            self._record_usage(completion)
            cost = self.calculate_cost(
                completion.usage.prompt_tokens,
                completion.usage.completion_tokens,
                prompt_audio_tokens(completion.usage),
            )
            self._update_llm_span_from_completion(completion, messages)
            return schema.model_validate(json_output), cost
        completion = await client.chat.completions.create(**request_kwargs)
        self._record_usage(completion)
        output = completion.choices[0].message.content
        cost = self.calculate_cost(
            completion.usage.prompt_tokens,
            completion.usage.completion_tokens,
            prompt_audio_tokens(completion.usage),
        )
        self._update_llm_span_from_completion(completion, messages)
        if schema:
            return schema.model_validate(trim_and_load_json(output)), cost
        return output, cost
