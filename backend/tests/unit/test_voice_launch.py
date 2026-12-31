"""Local voice runner argv and RTVI client params."""
import importlib.util
from unittest import TestCase, skipUnless

from voicerag.voice.launch import default_allowed_origins, pipecat_argv


class LaunchChecks(TestCase):
    def test_default_origins_are_the_local_widget(self):
        argv = pipecat_argv("voice", 7860)
        self.assertEqual(argv[:6], ["voice", "--host", "localhost", "--port", "7860", "-t"])
        self.assertEqual(argv[6], "webrtc")
        self.assertEqual(argv[7], "--allowed-origins")
        self.assertEqual(argv[8:], default_allowed_origins())
        self.assertNotIn("0.0.0.0", argv)

    def test_custom_origins_are_forwarded(self):
        argv = pipecat_argv("voice", 7860, ["http://localhost:3000"])
        self.assertEqual(argv[-2:], ["--allowed-origins", "http://localhost:3000"])


@skipUnless(importlib.util.find_spec("pipecat"), "Install the voice extra")
class RtviParamChecks(TestCase):
    def test_client_rtvi_keeps_speech_and_hides_metrics(self):
        from pipecat.processors.frameworks.rtvi import RTVIFunctionCallReportLevel

        from voicerag.voice.pipeline import client_rtvi_params

        params = client_rtvi_params()
        self.assertTrue(params.bot_output_enabled)
        self.assertTrue(params.bot_speaking_enabled)
        self.assertTrue(params.user_speaking_enabled)
        self.assertTrue(params.user_input_enabled)
        self.assertFalse(params.metrics_enabled)
        self.assertFalse(params.bot_llm_enabled)
        self.assertEqual(params.function_call_report_level["*"], RTVIFunctionCallReportLevel.NONE)
