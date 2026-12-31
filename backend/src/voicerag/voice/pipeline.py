"""One pipeline and one conversation per local WebRTC peer."""
import asyncio
from collections import deque
from time import monotonic, perf_counter

from pipecat.audio.vad.silero import SileroVADAnalyzer
from pipecat.audio.vad.vad_analyzer import VADParams
from pipecat.frames.frames import (
    InterruptionFrame, LLMContextFrame, OutputAudioRawFrame, TTSAudioRawFrame, TTSSpeakFrame,
    TTSStoppedFrame, TranscriptionFrame,
    VADUserStartedSpeakingFrame, VADUserStoppedSpeakingFrame,
)
from pipecat.pipeline.pipeline import Pipeline
from pipecat.pipeline.worker import PipelineWorker
from pipecat.processors.frameworks.rtvi import RTVIFunctionCallReportLevel, RTVIObserverParams
from pipecat.processors.aggregators.llm_context import LLMContext
from pipecat.processors.aggregators.llm_response_universal import LLMUserAggregator, LLMUserAggregatorParams
from pipecat.processors.frame_processor import FrameProcessor
from pipecat.services.deepgram.stt import DeepgramSTTService
from pipecat.services.deepgram.tts import DeepgramTTSService
from pipecat.transports.base_transport import TransportParams
from pipecat.transports.smallwebrtc.transport import SmallWebRTCTransport
from pipecat.workers.runner import WorkerRunner

from voicerag.agent.conversation import Conversation
from voicerag.core.config import VoiceConfig, load_agent_config, load_guardrails_config, load_voice_config


def client_rtvi_params() -> RTVIObserverParams:
    """Keep transcripts and speaking state. Hide metrics, traces, and tool payloads."""
    return RTVIObserverParams(
        bot_output_enabled=True,
        bot_speaking_enabled=True,
        user_speaking_enabled=True,
        user_transcription_enabled=True,
        user_input_enabled=True,
        metrics_enabled=False,
        bot_llm_enabled=False,
        user_llm_enabled=False,
        llm_raw_text_enabled=False,
        function_call_report_level={"*": RTVIFunctionCallReportLevel.NONE},
    )


class SpeechTiming(FrameProcessor):
    """Time the speech boundary and final transcript without retaining text."""

    def __init__(self):
        super().__init__()
        self.end = self.final = None

    async def process_frame(self, frame, direction):
        await super().process_frame(frame, direction)
        if isinstance(frame, VADUserStartedSpeakingFrame):
            self.end = self.final = None
        elif isinstance(frame, VADUserStoppedSpeakingFrame):
            self.end = perf_counter() - frame.stop_secs
        elif isinstance(frame, TranscriptionFrame):
            self.final = perf_counter()
        await self.push_frame(frame, direction)

    def take(self):
        end, final = self.end, self.final
        self.end = self.final = None
        events = {}
        if end is not None:
            events["turn_ready"] = round((perf_counter() - end) * 1000, 1)
            if final is not None:
                events["transcript"] = round((final - end) * 1000, 1)
        return end, events


class Speech(DeepgramTTSService):
    """Map provider contexts to live turns and enforce the socket flush budget."""

    def __init__(self, key, config: VoiceConfig):
        super().__init__(api_key=key, settings=self.Settings(voice=config.tts_model_id))
        self.active_turn = None
        self.contexts = {}
        self.flushes = deque()
        self.limit = config.flushes_per_minute

    async def process_frame(self, frame, direction):
        if isinstance(frame, TTSSpeakFrame):
            self.active_turn = frame.metadata.get("turn_id")
            if self.active_turn:
                current = self.listener.call.live if self.listener.call else None
                if current is None or current.turn_id != self.active_turn:
                    return
        await super().process_frame(frame, direction)

    async def on_turn_context_created(self, context_id):
        if self.active_turn:
            self.contexts.clear()
            self.contexts[context_id] = self.active_turn
        await super().on_turn_context_created(context_id)

    async def push_frame(self, frame, direction=None):
        # Output transports can rechunk PCM and drop the synthesis context ID.
        if isinstance(frame, TTSAudioRawFrame):
            turn = self.listener.call.live if self.listener.call else None
            if not self.listener.fixed and (not turn or self.contexts.get(frame.context_id) != turn.turn_id):
                return
            if turn and not self.listener.audio.is_set():
                turn.stamp("tts_audio")
                self.listener.audio.set()
        if direction is None:
            await super().push_frame(frame)
        else:
            await super().push_frame(frame, direction)

    async def flush_audio(self, context_id=None):
        now = monotonic()
        while self.flushes and self.flushes[0] <= now - 60:
            self.flushes.popleft()
        if len(self.flushes) >= self.limit:
            await self.push_error("Speech request budget reached", force_treat_as_permanent=True)
            return
        self.flushes.append(now)
        await super().flush_audio(context_id)


class TurnProcessor(FrameProcessor):
    """Keep the frame queue available for interruptions while the agent is running."""

    def __init__(self, conversation, config: VoiceConfig, fixed=False):
        super().__init__()
        self.call = conversation
        self.config = config
        self.fixed = fixed
        self.cancel_grace = load_agent_config().cancel_grace_seconds
        self.last_timestamp = None
        self.clock_frames = SpeechTiming()
        self.job = None
        self.finished = asyncio.Event()
        self.audio = asyncio.Event()

    async def stop_reply(self):
        job, self.job = self.job, None
        if job and not job.done():
            job.cancel()
        if self.call:
            await self.call.interrupt()
        if job:
            await asyncio.wait({job}, timeout=self.cancel_grace)

    async def process_frame(self, frame, direction):
        await super().process_frame(frame, direction)
        if isinstance(frame, InterruptionFrame):
            await self.stop_reply()
        if not isinstance(frame, LLMContextFrame):
            await self.push_frame(frame, direction)

    async def final_turn(self, aggregator, strategy, message):
        if message.timestamp and message.timestamp == self.last_timestamp:
            return
        self.last_timestamp = message.timestamp
        await self.stop_reply()
        self.finished.clear()
        self.audio.clear()
        start, timings = self.clock_frames.take()
        self.job = self.create_task(self.speak(message.content or "", start, timings), name="conversation")

    async def speak(self, text, started=None, timings=None):
        if self.fixed:
            await self.push_frame(TTSSpeakFrame(self.config.fixed_reply))
            return
        turn = await self.call.respond(text, turn_start=started, measurements=timings)
        if turn is None or self.call.live is not turn:
            return
        # One flush per complete reply, including turns with multiple searches.
        frame = TTSSpeakFrame(turn.reply)
        frame.metadata["turn_id"] = turn.turn_id
        deadline = turn.started + self.call.config.turn_seconds
        try:
            await self.push_frame(frame)
            remaining = deadline - perf_counter()
            async with asyncio.timeout(remaining):
                await asyncio.wait_for(self.audio.wait(), self.config.first_audio_seconds)
                await self.finished.wait()
                await asyncio.sleep(self.config.delivery_margin_seconds)
            self.call.mark_delivered(turn.turn_id)
        except TimeoutError:
            if self.call.live is not turn:
                return
            await self.call.interrupt(turn.turn_id)
            await self.push_error("Speech delivery timed out", force_treat_as_permanent=True)


class DeliveryTracker(FrameProcessor):
    """Transport events estimate server delivery only."""

    def __init__(self, speech, processor):
        super().__init__()
        self.speech = speech
        self.processor = processor

    async def process_frame(self, frame, direction):
        await super().process_frame(frame, direction)
        if isinstance(frame, InterruptionFrame):
            self.speech.contexts.clear()
            self.speech.active_turn = None
        turn = self.processor.call.live if self.processor.call else None
        if isinstance(frame, OutputAudioRawFrame) and turn and self.processor.audio.is_set():
            if "server_audio" not in turn.timings:
                turn.stamp("server_audio")
        if isinstance(frame, TTSStoppedFrame) and turn:
            if self.speech.contexts.get(frame.context_id) == turn.turn_id:
                if self.processor.audio.is_set():
                    self.speech.contexts.pop(frame.context_id, None)
                    self.processor.finished.set()
        await self.push_frame(frame, direction)


async def run_call(connection, session, key, *, fixed=False):
    config = load_voice_config()
    rules = load_guardrails_config()
    call = None if fixed else Conversation(session)
    transport = SmallWebRTCTransport(connection, TransportParams(audio_in_enabled=True, audio_out_enabled=True))
    stt = DeepgramSTTService(api_key=key, settings=DeepgramSTTService.Settings(model=config.stt_model_id))
    tts = Speech(key, config)
    context = LLMContext()
    vad = None
    if config.vad_enabled:
        vad = SileroVADAnalyzer(params=VADParams(
            start_secs=config.interrupt_delay_seconds, stop_secs=config.stop_seconds,
        ))
    user = LLMUserAggregator(context, params=LLMUserAggregatorParams(vad_analyzer=vad, empty_user_turn=None))
    processor = TurnProcessor(call, config, fixed)
    tts.listener = processor
    tracker = DeliveryTracker(tts, processor)
    pipeline = Pipeline([transport.input(), stt, processor.clock_frames, user, processor, tts, transport.output(), tracker])
    worker = PipelineWorker(
        pipeline,
        idle_timeout_secs=rules.idle_seconds,
        rtvi_observer_params=client_rtvi_params(),
    )

    @user.event_handler("on_user_turn_started")
    async def started(*_):
        await processor.stop_reply()

    @user.event_handler("on_user_turn_stopped")
    async def stopped(aggregator, strategy, message):
        context.set_messages([])
        await processor.final_turn(aggregator, strategy, message)

    @transport.event_handler("on_client_disconnected")
    async def disconnected(*_):
        if call:
            await call.close()
        await worker.cancel()

    try:
        async with asyncio.timeout(rules.max_call_seconds):
            runner = WorkerRunner(handle_sigint=False, handle_sigterm=False)
            await runner.add_workers(worker)
            await runner.run()
    except TimeoutError:
        await worker.cancel()
    finally:
        await processor.stop_reply()
        if call:
            await call.close()
