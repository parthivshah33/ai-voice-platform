"""Offline WebRTC delivery checks for the optional voice extra."""
import asyncio
import importlib.util
from types import SimpleNamespace
from unittest import IsolatedAsyncioTestCase, skipUnless
from unittest.mock import AsyncMock, Mock, patch

from voicerag.agent.conversation import Conversation
from voicerag.core.config import load_tenant_config, load_voice_config
from voicerag.rag.pipeline import RagSession


@skipUnless(importlib.util.find_spec("pipecat"), "Install the voice extra")
class TransportChecks(IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        from voicerag.voice import pipeline as voice

        self.voice = voice
        self.config = load_voice_config().model_copy(update={"delivery_margin_seconds": 0})
        self.runtime = SimpleNamespace(
            run=AsyncMock(return_value="Hello."), settle=Mock(), close=Mock(), cancel=AsyncMock()
        )
        self.call = Conversation(RagSession(tenant=load_tenant_config("zerodha")), runtime=self.runtime)
        self.processor = voice.TurnProcessor(self.call, self.config)
        self.addAsyncCleanup(self.call.close)

    async def test_queued_speech_is_not_committed_on_interrupt(self):
        self.processor.push_frame = AsyncMock()
        sent = asyncio.Event()

        async def push(frame):
            if isinstance(frame, self.voice.TTSSpeakFrame):
                sent.set()

        self.processor.push_frame.side_effect = push
        self.processor.job = asyncio.create_task(self.processor.speak("hello"))
        await asyncio.wait_for(sent.wait(), 2)
        turn = self.call.live
        await self.processor.stop_reply()
        self.call.mark_delivered(turn.turn_id)
        self.assertIsNone(self.call.live)
        self.runtime.settle.assert_called_once_with(turn, delivered=False)

    async def test_delivery_commits_one_reply(self):
        self.processor.push_frame = AsyncMock()
        self.processor.audio.set()
        self.processor.finished.set()
        await self.processor.speak("hello")
        self.processor.push_frame.assert_awaited_once()
        frame = self.processor.push_frame.await_args.args[0]
        self.assertIsInstance(frame, self.voice.TTSSpeakFrame)
        self.assertEqual(frame.text, "Hello.")
        turn = self.runtime.settle.call_args.args[0]
        self.assertEqual(frame.metadata["turn_id"], turn.turn_id)
        self.runtime.settle.assert_called_once_with(turn, delivered=True)

    async def test_deduplication_uses_the_aggregated_turn(self):
        self.processor.create_task = lambda coro, **kwargs: asyncio.create_task(coro)
        self.processor.speak = AsyncMock()
        message = SimpleNamespace(timestamp="start", content="How do I open an account?")
        await self.processor.final_turn(None, None, message)
        await self.processor.job
        await self.processor.final_turn(None, None, message)
        self.processor.speak.assert_awaited_once()
        self.assertEqual(self.processor.speak.await_args.args[0], message.content)

    async def test_transport_stop_belongs_to_its_turn(self):
        v = self.voice
        turn = await self.call.respond("hello")
        ctx = SimpleNamespace(contexts={"active": turn.turn_id, "stale": "other"})
        tracker = v.DeliveryTracker(ctx, self.processor)
        tracker.push_frame = AsyncMock()
        with patch.object(v.FrameProcessor, "process_frame", new=AsyncMock()):
            self.processor.audio.set()
            await tracker.process_frame(v.TTSStoppedFrame(context_id="stale"), None)
            self.assertFalse(self.processor.finished.is_set())
            await tracker.process_frame(v.TTSStoppedFrame(context_id="active"), None)
            self.assertTrue(self.processor.finished.is_set())
            self.processor.finished.clear()
            await tracker.process_frame(v.TTSStoppedFrame(context_id="active"), None)
            self.assertFalse(self.processor.finished.is_set())

    async def test_twenty_first_flush_does_not_reach_provider(self):
        v = self.voice
        service = v.Speech("fake", self.config)
        service.push_error = AsyncMock()
        with patch.object(v.DeepgramTTSService, "flush_audio", new=AsyncMock()) as send:
            for idx in range(21):
                await service.flush_audio(str(idx))
            self.assertEqual(send.await_count, 20)
            service.push_error.assert_awaited_once()
            service.flushes.clear()
            await service.flush_audio("next")
            self.assertEqual(send.await_count, 21)

    async def test_final_transcript_timing_is_consumed_once(self):
        v = self.voice
        tracker = self.processor.clock_frames
        tracker.push_frame = AsyncMock()
        with patch.object(v.FrameProcessor, "process_frame", new=AsyncMock()):
            await tracker.process_frame(v.VADUserStoppedSpeakingFrame(stop_secs=.3), None)
            await tracker.process_frame(v.TranscriptionFrame("hello", "caller", "now"), None)
        origin, timings = tracker.take()
        self.assertIsNotNone(origin)
        self.assertGreaterEqual(timings["turn_ready"], 300)
        self.assertGreaterEqual(timings["transcript"], 300)
        self.assertEqual(tracker.take(), (None, {}))

    async def test_boot_worker_without_microphone(self):
        from unittest.mock import MagicMock

        v = self.voice
        with patch.object(v.WorkerRunner, "run", new_callable=AsyncMock) as run:
            await v.run_call(MagicMock(), self.call.rag, "fake", fixed=True)
            run.assert_awaited_once()
