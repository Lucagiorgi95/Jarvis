"""Sessione vocale (`jarvis run --voice`): microfono → Jarvis → altoparlante, finché Ctrl+C.

Mostra in console lo stato, ciò che è stato capito e la risposta, per provare la voce a vista.
"""

from __future__ import annotations

import asyncio
import contextlib
import sys
from collections.abc import AsyncIterator, Callable

import structlog

from jarvis.app import JarvisApp, build_app
from jarvis.core.config import JarvisConfig
from jarvis.core.contracts import AudioFrame
from jarvis.core.events import (
    AssistantMessage,
    ConfirmationRequired,
    ErrorOccurred,
    Event,
    SpeakRequest,
    StateChanged,
    TranscriptReady,
)
from jarvis.core.states import AssistantState
from jarvis.voice.runtime import VoiceEngines, VoiceRuntime, load_engines
from jarvis.voice.tts import AudioSink

log = structlog.get_logger(__name__)
Writer = Callable[[str], None]
_ICONS = {
    AssistantState.LISTENING: "🎙️  ascolto…",
    AssistantState.THINKING: "💭 penso…",
    AssistantState.FOLLOW_UP: "👂 (può continuare senza wake word)",
}


class LiveView:
    """Traduce gli eventi in righe di console (solo lettura, nessuna logica)."""

    def __init__(self, write: Writer, name: str) -> None:
        self._write, self._name = write, name
        self._asked = ""  # domanda di conferma già stampata

    async def on_event(self, event: Event) -> None:
        if isinstance(event, StateChanged) and event.new in _ICONS:
            self._write(f"  {_ICONS[event.new]}\n")
        elif isinstance(event, TranscriptReady):
            self._write(f"Lei › {event.text or '(non ho capito)'}\n")
        elif isinstance(event, AssistantMessage):
            self._write(f"{self._name} › {event.text}\n")
        elif isinstance(event, ConfirmationRequired):
            self._asked = event.summary
            self._write(f"  🔐 {event.summary}\n")
        elif isinstance(event, SpeakRequest) and event.text != self._asked:
            self._write(f"  🔔 {event.text}\n")
        elif isinstance(event, ErrorOccurred):
            self._write(f"  ⚠️  {event.message}\n")


async def start_voice(
    cfg: JarvisConfig,
    *,
    fake_llm: bool = False,
    engines: VoiceEngines | None = None,
    frames: AsyncIterator[AudioFrame] | None = None,
    sink: AudioSink | None = None,
    write: Writer | None = None,
    app: JarvisApp | None = None,
) -> tuple[JarvisApp, VoiceRuntime]:
    """Costruisce app + voce; i modelli si caricano in un thread (l'event loop resta libero)."""
    out = write or _stdout
    app = app or build_app(cfg, fake_llm=fake_llm, voice=True)
    view = LiveView(out, cfg.app.name)
    for etype in (StateChanged, TranscriptReady, AssistantMessage, ErrorOccurred):
        app.bus.subscribe(etype, view.on_event, name="live.view")
    if engines is None:
        out("Carico i modelli vocali…\n")
        engines, _ = await asyncio.gather(
            asyncio.to_thread(load_engines, cfg), app.context.warm_up()
        )
    voice = VoiceRuntime(cfg, app.bus, engines, frames=frames, sink=sink)
    try:
        await voice.start()
    except BaseException:  # es. nessun microfono: niente pezzi lasciati accesi
        await voice.aclose()
        raise
    return app, voice


async def run_voice(
    cfg: JarvisConfig,
    *,
    fake_llm: bool = False,
    write: Writer | None = None,
) -> None:
    out = write or _stdout
    app, voice = await start_voice(cfg, fake_llm=fake_llm, write=out)
    out('Pronto. Dica "Hey Jarvis" (Ctrl+C per uscire).\n')
    try:
        await asyncio.Event().wait()
    finally:
        with contextlib.suppress(Exception):
            await voice.aclose()
        await app.aclose()
        log.info("voice_session_closed")


def run_live(cfg: JarvisConfig, *, fake_llm: bool = False) -> None:
    with contextlib.suppress(KeyboardInterrupt):
        asyncio.run(run_voice(cfg, fake_llm=fake_llm))
    _stdout("\nA presto.\n")


def _stdout(text: str) -> None:
    sys.stdout.write(text)
    sys.stdout.flush()
