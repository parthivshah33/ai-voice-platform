"""Generation and tenant prompt config loaders."""
import os
import unittest
from unittest.mock import patch

from voicerag.core.config import load_generation_config, load_tenant_config
from voicerag.core.errors import ConfigError


class GenerationConfigTests(unittest.TestCase):
    def test_generation_yaml_loads_knobs_and_resolved_openai_task(self) -> None:
        with patch.dict(os.environ, {"APP_ENV": "development"}, clear=False):
            config = load_generation_config()
        self.assertEqual(config.provider, "openai")
        self.assertEqual(config.client, "openai_like")
        self.assertEqual(config.model_id, "gpt-6-luna")
        self.assertEqual(config.reasoning_effort, "low")
        self.assertEqual(config.base_url, "https://api.openai.com/v1")
        self.assertEqual(config.api_key_env, "OPENAI_API_KEY")
        self.assertEqual(config.temperature, 0.2)
        self.assertEqual(config.max_tokens, 2048)
        self.assertEqual(config.history_turns, 4)
        self.assertEqual(config.refusal_text, "I don't know.")

    def test_tenant_yaml_loads_display_name_and_policy_lines(self) -> None:
        tenant = load_tenant_config("zerodha")
        self.assertEqual(tenant.display_name, "Zerodha")
        self.assertTrue(tenant.policy_lines)
        self.assertTrue(all(isinstance(line, str) and line.strip() for line in tenant.policy_lines))

    def test_tenant_yaml_requires_display_name_and_policy_lines(self) -> None:
        from pathlib import Path
        from tempfile import TemporaryDirectory

        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            tenants = root / "tenants"
            tenants.mkdir()
            (tenants / "missing-name.yaml").write_text(
                "tenant_id: demo\nsite_url: https://example.com/\nseed_urls: []\n"
                "collection_suffix: demo\npolicy_lines:\n  - Stay on topic.\n",
                encoding="utf-8",
            )
            (tenants / "missing-policy.yaml").write_text(
                "tenant_id: demo\ndisplay_name: Demo\nsite_url: https://example.com/\n"
                "seed_urls: []\ncollection_suffix: demo\n",
                encoding="utf-8",
            )
            with patch("voicerag.core.config.config_dir", return_value=root):
                with self.assertRaises(ConfigError):
                    load_tenant_config("missing-name")
                with self.assertRaises(ConfigError):
                    load_tenant_config("missing-policy")


class GenerationRuntimeConfigTests(unittest.TestCase):
    def test_missing_api_key_fails_when_runtime_is_required(self) -> None:
        from voicerag.core.config import GenerationConfig, require_generation_runtime

        config = GenerationConfig(
            provider="openai",
            client="openai_like",
            model_id="gpt-6-luna",
            base_url="https://api.openai.com/v1",
            api_key_env="OPENAI_API_KEY",
            temperature=0.2,
            max_tokens=256,
            history_turns=4,
            refusal_text="I don't know.",
        )
        with patch.dict(os.environ, {"OPENAI_API_KEY": ""}, clear=False):
            with self.assertRaises(ConfigError):
                require_generation_runtime(config)


if __name__ == "__main__":
    unittest.main()
