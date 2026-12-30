"""LLM task routing, APP_ENV production lock, and resilience stubs."""
import os
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from voicerag.core.errors import ConfigError


LLM_YAML = """
providers:
  groq:
    client: openai_like
    base_url: https://api.groq.com/openai/v1
    api_key_env: GROQ_API_KEY
  openai:
    client: openai_like
    base_url: https://api.openai.com/v1
    api_key_env: OPENAI_API_KEY
  openrouter:
    client: openai_like
    base_url: https://openrouter.ai/api/v1
    api_key_env: OPENROUTER_API_KEY
  gemini:
    client: gemini
    api_key_env: GEMINI_API_KEY
tasks:
  generation:
    provider: openai
    model_id: gpt-6-luna
    reasoning_effort: low
  eval:
    provider: openai
    model_id: gpt-6-luna
    reasoning_effort: low
production:
  generation:
    provider: openai
    model_id: gpt-6-luna
    reasoning_effort: low
  eval:
    provider: openai
    model_id: gpt-6-luna
    reasoning_effort: low
resilience:
  timeout_seconds: 30
  max_retries: 0
  retry_backoff_seconds: 1
  fallback:
    generation:
      provider: null
      model_id: null
    eval:
      provider: null
      model_id: null
"""


def _write_llm_yaml(root: Path, text: str = LLM_YAML) -> None:
    (root / "llm.yaml").write_text(text, encoding="utf-8")


class LlmTaskRoutingTests(unittest.TestCase):
    def test_development_maps_generation_and_eval_to_openai_luna(self) -> None:
        from voicerag.core.config import resolve_llm_task

        with patch.dict(os.environ, {"APP_ENV": "development"}, clear=False):
            generation = resolve_llm_task("generation")
            judge = resolve_llm_task("eval")
        self.assertEqual(generation.provider, "openai")
        self.assertEqual(generation.client, "openai_like")
        self.assertEqual(generation.model_id, "gpt-6-luna")
        self.assertEqual(generation.reasoning_effort, "low")
        self.assertEqual(generation.api_key_env, "OPENAI_API_KEY")
        self.assertEqual(judge.provider, "openai")
        self.assertEqual(judge.model_id, "gpt-6-luna")
        self.assertEqual(judge.reasoning_effort, "low")
        self.assertEqual(judge.api_key_env, "OPENAI_API_KEY")

    def test_missing_app_env_defaults_to_development_mapping(self) -> None:
        from voicerag.core.config import resolve_llm_task

        env = {key: value for key, value in os.environ.items() if key != "APP_ENV"}
        with patch.dict(os.environ, env, clear=True):
            generation = resolve_llm_task("generation")
        self.assertEqual(generation.provider, "openai")
        self.assertEqual(generation.model_id, "gpt-6-luna")

    def test_production_forces_openai_for_generation_and_eval(self) -> None:
        from voicerag.core.config import resolve_llm_task

        with patch.dict(os.environ, {"APP_ENV": "production"}, clear=False):
            generation = resolve_llm_task("generation")
            judge = resolve_llm_task("eval")
        self.assertEqual(generation.provider, "openai")
        self.assertEqual(generation.model_id, "gpt-6-luna")
        self.assertEqual(judge.provider, "openai")
        self.assertEqual(judge.model_id, "gpt-6-luna")

    def test_production_rejects_non_openai_production_block(self) -> None:
        from voicerag.core.config import resolve_llm_task

        bad = LLM_YAML.replace(
            "production:\n  generation:\n    provider: openai\n    model_id: gpt-6-luna",
            "production:\n  generation:\n    provider: groq\n    model_id: qwen/qwen3-32b",
        )
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            _write_llm_yaml(root, bad)
            with patch("voicerag.core.config.config_dir", return_value=root):
                with patch.dict(os.environ, {"APP_ENV": "production"}, clear=False):
                    with self.assertRaises(ConfigError) as raised:
                        resolve_llm_task("generation")
        self.assertIn("openai", str(raised.exception).lower())

    def test_unknown_provider_raises(self) -> None:
        from voicerag.core.config import resolve_llm_task

        bad = LLM_YAML.replace(
            "provider: openai\n    model_id: gpt-6-luna\n    reasoning_effort: low",
            "provider: mystery\n    model_id: x",
            1,
        )
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            _write_llm_yaml(root, bad)
            with patch("voicerag.core.config.config_dir", return_value=root):
                with patch.dict(os.environ, {"APP_ENV": "development"}, clear=False):
                    with self.assertRaises(ConfigError) as raised:
                        resolve_llm_task("generation")
        self.assertIn("mystery", str(raised.exception).lower())

    def test_resilience_stubs_load_without_enabling_fallback(self) -> None:
        from voicerag.core.config import resolve_llm_task

        with patch.dict(os.environ, {"APP_ENV": "development"}, clear=False):
            generation = resolve_llm_task("generation")
        self.assertEqual(generation.timeout_seconds, 30)
        self.assertEqual(generation.max_retries, 0)
        self.assertEqual(generation.retry_backoff_seconds, 1)
        self.assertIsNone(generation.fallback_provider)
        self.assertIsNone(generation.fallback_model_id)

    def test_invalid_app_env_raises(self) -> None:
        from voicerag.core.config import app_env

        with patch.dict(os.environ, {"APP_ENV": "staging"}, clear=False):
            with self.assertRaises(ConfigError):
                app_env()


if __name__ == "__main__":
    unittest.main()
