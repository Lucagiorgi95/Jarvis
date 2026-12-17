"""TTS: Kokoro v1.0 (kokoro-onnx, CPU) e SpeechWorker che parla per proposizioni (ADR-005)."""

from __future__ import annotations

import asyncio
import contextlib
import time
from collections.abc import AsyncIterator, Callable
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any, Protocol
from uuid import UUID

import numpy as np
import structlog

from jarvis.core.bus import EventBus, Subscription
from jarvis.core.contracts import AudioClip, TTSEngine
from jarvis.core.errors import ExternalServiceError, JarvisError
from jarvis.core.events import (
    AssistantMessage,
    AssistantTextDelta,
    BargeIn,
    CancelRequested,
    ErrorOccurred,
    PlaybackFinished,
    PlaybackStarted,
    SpeakRequest,
)
from jarvis.voice.clauses import ClauseSplitter

log = structlog.get_logger(__name__)


class KokoroTTS:
    """`TTSEngine` Kokoro: un clip a 24 kHz per testo, sintesi in un thread dedicato."""

    def __init__(self, model_dir: Path, *, lang: str = "it", speed: float = 1.0) -> None:
        from kokoro_onnx import Kokoro  # noqa: PLC0415  (extra voice)

        start = time.monotonic()
        self._kokoro: Any = Kokoro(
            str(model_dir / "kokoro-v1.0.onnx"), str(model_dir / "voices-v1.0.bin")
        )
        self._lang, self._speed = lang, speed
        self._executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="tts")
        log.info("tts_loaded", load_s=round(time.monotonic() - start, 1))

    def warm_up(self, voice: str) -> None:
        """Le prime sintesi di ogni lunghezza sono lente (forme ONNX nuove): una corta e una
        lunga all'avvio (bloccante, ~2 s). Con la sola corta la prima frase lunga costava 1,7 s."""
        self._create("Pronto.", voice)
        self._create("Sono le quindici e trenta di giovedì diciassette dicembre, Signore.", voice)

    def _create(self, text: str, voice: str) -> AudioClip:
        samples, rate = self._kokoro.create(text, voice=voice, speed=self._speed, lang=self._lang)
        pcm = (np.clip(samples, -1, 1) * 32767).astype(np.int16).tobytes()
        return AudioClip(pcm=pcm, sample_rate=int(rate))

    async def synthesize(self, text: str, *, voice: str) -> AsyncIterator[AudioClip]:
        loop = asyncio.get_running_loop()
        try:
            clip = await loop.run_in_executor(self._executor, self._create, text, voice)
        except Exception as exc:  # errori di fonemizzazione/onnxruntime
            raise ExternalServiceError(f"TTS fallito: {exc}", service="tts") from exc
        yield clip

    def close(self) -> None:
        self._executor.shutdown(wait=False, cancel_futures=True)


class AudioSink(Protocol):
    def play(self, clip: AudioClip) -> None: ...
    def stop(self) -> None: ...
    async def wait_done(self) -> None: ...


class SpeechWorker:
    """Delta dell'assistente → proposizioni → sintesi → riproduzione, in pipeline."""

    def __init__(
        self,
        engine: TTSEngine,
        sink: AudioSink,
        bus: EventBus,
        *,
        voice: str,
        normalize: Callable[[str], str] = str.strip,
    ) -> None:
        self._engine = engine
        self._sink = sink
        self._bus = bus
        self._voice = voice
        self._normalize = normalize
        self._splitter = ClauseSplitter()
        self._queue: asyncio.Queue[str | None] = asyncio.Queue()  # None = fine enunciato
        self._playing = False  # PlaybackStarted pubblicato per l'enunciato corrente
        self._subs: list[Subscription] = []
        self._task: asyncio.Task[None] | None = None
        self._turn_id: UUID | None = None
        self._turn_start: float | None = None  # None dopo il primo audio del turno

    def start(self) -> None:
        self._subs = [
            self._bus.subscribe(AssistantTextDelta, self._on_delta, name="voice.tts.delta"),
            self._bus.subscribe(AssistantMessage, self._on_message, name="voice.tts.end"),
            self._bus.subscribe(SpeakRequest, self._on_speak, name="voice.tts.speak"),
            self._bus.subscribe(CancelRequested, self._on_cancel, name="voice.tts.cancel"),
            self._bus.subscribe(BargeIn, self._on_cancel, name="voice.tts.barge_in"),
        ]
        self._task = asyncio.create_task(self._consume(), name="voice.tts")

    async def aclose(self) -> None:
        for sub in self._subs:
            await sub.unsubscribe()
        if self._task is not None:
            self._task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await self._task

    def say(self, text: str) -> None:
        """Mette in coda un testo completo (diviso in proposizioni)."""
        for clause in [*self._splitter.feed(text + " "), *self._splitter.flush()]:
            self._queue.put_nowait(clause)
        self._queue.put_nowait(None)

    async def stop(self) -> None:
        """Silenzio subito: coda svuotata, sintesi in corso scartata, riproduzione fermata."""
        self._splitter.reset()
        while not self._queue.empty():
            self._queue.get_nowait()
        if self._task is not None and not self._task.done():
            self._task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await self._task
            self._task = asyncio.create_task(self._consume(), name="voice.tts")
        self._sink.stop()
        self._turn_id = self._turn_start = None
        self._playing = False  # interrotto: nessun PlaybackFinished (lo stato lo decide chi ferma)

    async def _on_delta(self, event: AssistantTextDelta) -> None:
        if event.turn_id != self._turn_id:
            self._turn_id, self._turn_start = event.turn_id, time.monotonic()
        for clause in self._splitter.feed(event.text):
            self._queue.put_nowait(clause)

    async def _on_message(self, event: AssistantMessage) -> None:
        for clause in self._splitter.flush():
            self._queue.put_nowait(clause)
        self._queue.put_nowait(None)

    async def _on_speak(self, event: SpeakRequest) -> None:
        self.say(event.text)

    async def _on_cancel(self, event: CancelRequested | BargeIn) -> None:
        await self.stop()

    async def _consume(self) -> None:
        while True:
            clause = await self._queue.get()
            if clause is None:
                await self._end_utterance()
                continue
            text = self._normalize(clause)
            if not text:
                continue
            try:
                async for clip in self._engine.synthesize(text, voice=self._voice):
                    self._sink.play(clip)
                    if not self._playing:
                        self._playing = True
                        self._bus.publish(PlaybackStarted(turn_id=self._turn_id))
                    if self._turn_start is not None:
                        log.info(
                            "tts_first_audio",
                            ms=round((time.monotonic() - self._turn_start) * 1000),
                        )
                        self._turn_start = None
            except Exception as exc:  # il worker vive quanto l'app: un errore non lo spegne
                log.error("tts_failed", error=repr(exc))
                message = str(exc) if isinstance(exc, JarvisError) else "errore interno del TTS"
                self._bus.publish(ErrorOccurred(module="tts", message=message, recoverable=True))

    async def _end_utterance(self) -> None:
        """Fine enunciato: attende che l'audio finisca, poi `PlaybackFinished` (anche se non
        c'era niente da dire: chi aspetta la fine del parlato non resta appeso)."""
        if self._playing:
            await self._sink.wait_done()
            if not self._queue.empty():  # un altro enunciato è già in coda: si continua a parlare
                return
        self._playing = False
        self._bus.publish(PlaybackFinished(turn_id=self._turn_id))
