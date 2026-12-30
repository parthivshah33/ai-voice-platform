"""DeepEval judge routing without calling a live model."""
import os
import unittest
from unittest.mock import patch

from evals.bootstrap import ensure_import_paths

ensure_import_paths()

from evals.deepeval_adapter import build_judge
from voicerag.core.config import load_evals_config


class JudgeRoutingTests(unittest.TestCase):
    def test_development_uses_configured_openai_luna_judge(self) -> None:
        with patch.dict(
            os.environ,
            {"APP_ENV": "development", "OPENAI_API_KEY": "oa-key"},
            clear=False,
        ):
            config = load_evals_config()
            with patch("evals.openai_judge.CachedOpenAIJudge") as openai_model:
                openai_model.return_value = object()
                judge = build_judge(config)
        self.assertIs(judge, openai_model.return_value)
        openai_model.assert_called_once()
        kwargs = openai_model.call_args.kwargs
        self.assertEqual(kwargs["model"], "gpt-6-luna")
        self.assertEqual(kwargs["api_key"], "oa-key")
        self.assertEqual(kwargs["generation_kwargs"], {"reasoning_effort": "low"})
        self.assertGreaterEqual(kwargs["expected_reuses"], 1)

    def test_gemini_eval_task_uses_gemini_model(self) -> None:
        with patch.dict(
            os.environ,
            {"APP_ENV": "development", "GEMINI_API_KEY": "gem-key"},
            clear=False,
        ):
            config = load_evals_config()
            gemini_judge = config.judge.model_copy(
                update={
                    "provider": "gemini",
                    "client": "gemini",
                    "model_id": "gemini-3.7-flash",
                    "api_key_env": "GEMINI_API_KEY",
                    "api_base_url": None,
                    "reasoning_effort": None,
                }
            )
            config = config.model_copy(update={"judge": gemini_judge})
            with patch("evals.gemini_judge.PacedGeminiModel") as gemini_model:
                gemini_model.return_value = object()
                judge = build_judge(config)
        self.assertIs(judge, gemini_model.return_value)
        kwargs = gemini_model.call_args.kwargs
        self.assertEqual(kwargs["model"], "gemini-3.7-flash")
        self.assertEqual(kwargs["api_key"], "gem-key")


if __name__ == "__main__":
    unittest.main()
