"""`jarvis chat`: chat da terminale con streaming.

Il REPL gira nel thread principale (input bloccante); ogni turno gira in un `asyncio.Runner`
persistente, così Ctrl+C durante la risposta annulla solo il turno e non chiude la chat.
"""

from __future__ import annotations

import asyncio
import sys
from collections.abc import Callable

from jarvis.app import JarvisApp, build_app
from jarvis.core.config import JarvisConfig
from jarvis.core.events import (
    AssistantMessage,
    AssistantTextDelta,
    ConfirmationRequired,
    Event,
    SpeakRequest,
    StateChanged,
    UserTextInput,
)
from jarvis.core.states import AssistantState

HELP = "Comandi: /ctx (token per sezione) · /stato · /reset (nuova conversazione) · /esci"
Writer = Callable[[str], None]


class ChatView:
    """Sottoscrittore del bus che stampa la risposta e segnala la fine del turno."""

    def __init__(self, write: Writer) -> None:
        self._write = write
        self.turn_over = asyncio.Event()
        self._asked = ""  # domanda di conferma: già stampata, non ripeterla

    async def on_event(self, event: Event) -> None:
        if isinstance(event, AssistantTextDelta):
            self._write(event.text)
        elif isinstance(event, AssistantMessage):
            self._write("\n")
        elif isinstance(event, ConfirmationRequired):  # la prossima riga è la risposta
            self._asked = event.summary
            self._write(f"\n  🔐 {event.summary}\n")
            self.turn_over.set()
        elif isinstance(event, SpeakRequest) and event.text != self._asked:
            self._write(f"\n  🔔 {event.text}\n")  # avvisi fuori turno (timer…)
        elif isinstance(event, StateChanged) and event.new is AssistantState.IDLE:
            self.turn_over.set()


class ChatSession:
    def __init__(self, app: JarvisApp, write: Writer) -> None:
        self.app = app
        self.write = write
        self.view = ChatView(write)
        app.bus.subscribe("*", self.view.on_event, name="cli.chat")

    async def ask(self, text: str) -> None:
        self.view.turn_over.clear()
        self.write(f"{self.app.cfg.app.name} › ")
        self.app.bus.publish(UserTextInput(text=text, source="cli"))
        await self.view.turn_over.wait()

    async def cancel(self) -> None:
        await self.app.orchestrator.cancel_turn()
        self.write("\n[risposta annullata]\n")

    async def command(self, line: str) -> bool:
        """Esegue un comando `/…`; False per uscire."""
        cmd = line.strip().lower()
        if cmd in {"/esci", "/exit", "/quit"}:
            return False
        if cmd == "/reset":
            await self.app.context.reset()
            self.write("[nuova conversazione]\n")
        elif cmd == "/ctx":
            stats = self.app.context.stats()
            self.write(" · ".join(f"{k} {v}" for k, v in stats.items()) + "\n")
        elif cmd == "/stato":
            o = self.app.orchestrator
            self.write(
                f"stato {o.state.value} · modello {self.app.cfg.llm.model} · "
                f"turni {self.app.context.stats()['turni']}\n"
            )
        else:
            self.write(HELP + "\n")
        return True


def run_chat(
    cfg: JarvisConfig,
    *,
    fake: bool,
    read: Callable[[str], str] = input,
    write: Writer | None = None,
) -> None:
    out: Writer = write or _stdout
    with asyncio.Runner() as runner:
        session = runner.run(_start(cfg, fake, out))
        out(f"{cfg.app.name} pronto. {HELP}\n")
        try:
            _loop(runner, session, read, out)
        finally:
            runner.run(session.app.aclose())


def _loop(
    runner: asyncio.Runner, session: ChatSession, read: Callable[[str], str], out: Writer
) -> None:
    while True:
        try:
            line = read("Tu › ").strip()
        except (EOFError, KeyboardInterrupt):
            out("\n")
            return
        if not line:
            continue
        if line.startswith("/"):
            if not runner.run(session.command(line)):
                return
            continue
        try:
            runner.run(session.ask(line))
        except KeyboardInterrupt:
            runner.run(session.cancel())


async def _start(cfg: JarvisConfig, fake: bool, out: Writer) -> ChatSession:
    session = ChatSession(build_app(cfg, fake_llm=fake), out)
    if not fake:
        await session.app.context.warm_up()  # prefisso in cache: primo turno rapido (ADR-004)
    return session


def _stdout(text: str) -> None:
    sys.stdout.write(text)
    sys.stdout.flush()
