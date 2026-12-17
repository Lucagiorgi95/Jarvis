"""Pipeline vocale: microfono → wake word / cattura della frase; barge-in e anti-eco.

Anti-eco half-duplex (FR-VOC-009): mentre Jarvis parla la cattura della frase è spenta e
ascolta solo la wake word (barge-in); dopo il segnale sonoro e alla fine della riproduzione
c'è una breve finestra "sorda" perché la coda del proprio audio non venga trascritta.
"""

from __future__ import annotations

import asyncio
import contextlib
import time
from collections.abc import AsyncIterator, Callable

import structlog

from jarvis.core.bus import EventBus, Subscription
from jarvis.core.contracts import AudioFrame
from jarvis.core.events import BargeIn, CancelRequested, PlaybackFinished, StateChanged
from jarvis.core.states import AssistantState
from jarvis.voice.vad import Endpointer, EndpointState
from jarvis.voice.wake import WakeLoop

log = structlog.get_logger(__name__)
_BUSY = (AssistantState.THINKING, AssistantState.ACTING, AssistantState.SPEAKING)


class VoicePipeline:
    def __init__(
        self,
        bus: EventBus,
        frames: AsyncIterator[AudioFrame],
        wake: WakeLoop,
        endpointer: Endpointer,
        *,
        chime: Callable[[], None] | None = None,
        follow_up_s: float = 0.0,
        deaf_s: float = 0.3,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._bus = bus
        self._frames = frames
        self._wake = wake
        self._endpointer = endpointer
        self._chime = chime
        self._follow_up_s = follow_up_s
        self._deaf_s = deaf_s
        self._clock = clock
        self._deaf_until = 0.0
        self._state = AssistantState.IDLE
        self._subs: list[Subscription] = []
        self._task: asyncio.Task[None] | None = None

    def start(self) -> None:
        self._subs = [
            self._bus.subscribe(StateChanged, self._on_state, name="voice.pipeline.state"),
            self._bus.subscribe(PlaybackFinished, self._on_playback_done, name="voice.pipeline"),
        ]
        self._task = asyncio.create_task(self._run(), name="voice.pipeline")

    async def stop(self) -> None:
        for sub in self._subs:
            await sub.unsubscribe()
        if self._task is not None:
            self._task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await self._task

    async def _run(self) -> None:
        async for frame in self._frames:
            await self.process(frame)

    async def process(self, frame: AudioFrame) -> None:
        """Instrada un frame (pubblico per i test e per sorgenti diverse dal microfono)."""
        if frame.ts < self._deaf_until:
            return
        if self._endpointer.state in (EndpointState.WAITING, EndpointState.SPEECH):
            state = await self._endpointer.feed(frame)
            await self._wake.feed(frame)  # inattivo: solo per tenere fresche le sue feature
            if state in (EndpointState.ENDED, EndpointState.TIMEOUT):
                self._endpointer.disarm()
                self._wake.active = True
                if state is EndpointState.TIMEOUT:
                    self._bus.publish(CancelRequested(reason="nessun parlato"))
            return
        if await self._wake.feed(frame):
            if self._state in _BUSY:  # il silenzio improvviso è già il segnale
                log.info("barge_in", state=self._state.value)
                self._bus.publish(BargeIn())
            elif self._chime is not None:
                self._chime()
            self._listen(timeout_s=None)

    def _listen(self, timeout_s: float | None) -> None:
        self._wake.active = False
        self._deaf_until = self._clock() + self._deaf_s
        self._endpointer.arm(timeout_s=timeout_s)

    async def _on_state(self, event: StateChanged) -> None:
        self._state = event.new

    async def _on_playback_done(self, event: PlaybackFinished) -> None:
        if self._follow_up_s > 0:
            self._listen(timeout_s=self._follow_up_s)  # risposta breve senza wake word
        else:
            self._deaf_until = self._clock() + self._deaf_s
