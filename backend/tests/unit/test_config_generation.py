"""Generation and tenant prompt config loaders."""
import unittest

from voicerag.core.config import load_generation_config, load_tenant_config
from voicerag.core.errors import ConfigError


class GenerationConfigTests(unittest.TestCase):
    def test_generation_yaml_loads_openai_compatible_switch_fields(self) -> None:
        config = load_generation_config()
        self.assertEqual(config.provider, "openrouter")
        self.assertIsNone(config.model_id)
        self.assertEqual(config.base_url, "https://openrouter.ai/api/v1")
        self.assertEqual(config.api_key_env, "OPENROUTER_API_KEY")
        self.assertEqual(config.temperature, 0.2)
        self.assertEqual(config.max_tokens, 256)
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
        from unittest.mock import patch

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
    def test_missing_model_id_fails_only_when_runtime_is_required(self) -> None:
        from voicerag.core.config import require_generation_runtime

        config = load_generation_config()
        self.assertIsNone(config.model_id)
        with self.assertRaises(ConfigError):
            require_generation_runtime(config)

    def test_missing_api_key_fails_when_runtime_is_required(self) -> None:
        import os
        from unittest.mock import patch

        from voicerag.core.config import GenerationConfig, require_generation_runtime

        config = GenerationConfig(
            provider="openai",
            model_id="gpt-4o-mini",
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
