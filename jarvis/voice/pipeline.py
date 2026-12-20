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

import numpy as np
import structlog

from jarvis.core.bus import EventBus, Subscription
from jarvis.core.contracts import AudioFrame
from jarvis.core.events import (
    AudioLevel,
    BargeIn,
    CancelRequested,
    ConfirmationResolved,
    Event,
    ListenRequested,
    PlaybackFinished,
    PrivacyChanged,
    StateChanged,
    UserTextInput,
    WakeWordDetected,
)
from jarvis.core.states import AssistantState
from jarvis.voice.audio_io import pcm_level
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
        self.private = False  # modalità privata: ogni frame viene scartato
        self._subs: list[Subscription] = []
        self._task: asyncio.Task[None] | None = None

    def start(self) -> None:
        self._subs = [
            self._bus.subscribe(StateChanged, self._on_state, name="voice.pipeline.state"),
            self._bus.subscribe(PlaybackFinished, self._on_playback_done, name="voice.pipeline"),
            self._bus.subscribe(PrivacyChanged, self._on_privacy, name="voice.pipeline.privacy"),
            self._bus.subscribe(ListenRequested, self._on_listen, name="voice.pipeline.ptt"),
            *(
                self._bus.subscribe(kind, self._on_moved_on, name="voice.pipeline.end")
                for kind in (CancelRequested, UserTextInput, ConfirmationResolved)
            ),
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
        if self.private or frame.ts < self._deaf_until:
            return
        if self._endpointer.state in (EndpointState.WAITING, EndpointState.SPEECH):
            level = pcm_level(np.frombuffer(frame.pcm, dtype=np.int16))
            self._bus.publish(AudioLevel(source="mic", level=level))
            state = await self._endpointer.feed(frame)
            await self._wake.feed(frame)  # inattivo: solo per tenere fresche le sue feature
            if state in (EndpointState.ENDED, EndpointState.TIMEOUT):
                self._endpointer.disarm()
                self._wake.active = True
                if state is EndpointState.TIMEOUT:
                    self._on_silence()
            return
        if await self._wake.feed(frame):
            self._activate()

    def _activate(self) -> None:
        """Dopo la wake word o il pulsante: segnale (o interruzione) e ascolto."""
        if self._state in _BUSY:  # il silenzio improvviso è già il segnale
            log.info("barge_in", state=self._state.value)
            self._bus.publish(BargeIn())
        elif self._chime is not None:
            self._chime()
        self._listen(timeout_s=None)

    def _on_silence(self) -> None:
        """Nessuno parla: si smette di ascoltare, ma una conferma in attesa non si annulla per
        questo (ha il suo timeout, e si può rispondere anche dall'HUD): si resta in ascolto."""
        if self._state is AssistantState.AWAITING_CONFIRMATION:
            self._listen(timeout_s=None)
        else:
            self._bus.publish(CancelRequested(reason="nessun parlato"))

    def _listen(self, timeout_s: float | None) -> None:
        self._wake.active = False
        self._deaf_until = self._clock() + self._deaf_s
        self._endpointer.arm(timeout_s=timeout_s)

    async def _on_state(self, event: StateChanged) -> None:
        self._state = event.new

    async def _on_playback_done(self, event: PlaybackFinished) -> None:
        if self.private:
            return
        if self._follow_up_s > 0:
            self._listen(timeout_s=self._follow_up_s)  # risposta breve senza wake word
        else:
            self._deaf_until = self._clock() + self._deaf_s

    async def _on_moved_on(self, event: Event) -> None:
        """Annullato, scritto o confermato col pulsante: si smette di ascoltare. Altrimenti il
        "nessun parlato" in arrivo annullerebbe il turno successivo."""
        self._endpointer.disarm()
        self._wake.active = True

    async def _on_privacy(self, event: PrivacyChanged) -> None:
        self.private = event.on
        self._endpointer.disarm()
        self._wake.active = True

    async def _on_listen(self, event: ListenRequested) -> None:
        """Push-to-talk dall'HUD: come la wake word, senza doverla dire."""
        if self.private or self._endpointer.state in (EndpointState.WAITING, EndpointState.SPEECH):
            return
        if self._state not in _BUSY:
            self._bus.publish(WakeWordDetected(score=1.0))
        self._activate()
