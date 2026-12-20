"""Collegamenti WebSocket: eventi → browser, comandi del browser → bus."""

from __future__ import annotations

import asyncio
import contextlib
from collections.abc import Awaitable, Callable
from typing import Annotated, Any, Literal

import structlog
from pydantic import BaseModel, ConfigDict, Field, TypeAdapter, ValidationError

from jarvis.api.view import HudView
from jarvis.core.bus import EventBus, Subscription
from jarvis.core.events import (
    AudioLevel,
    CancelRequested,
    Event,
    ListenRequested,
    PrivacyChanged,
    UserTextInput,
)

log = structlog.get_logger(__name__)
CLIENT_QUEUE = 512
MAX_CLIENTS = 8
# (call_id, approvata, pin) → False se quella conferma non è più in attesa
Resolver = Callable[[str, bool, str], bool]


class _Command(BaseModel):
    model_config = ConfigDict(extra="forbid")


class TextCommand(_Command):
    type: Literal["text"]
    text: str = Field(min_length=1, max_length=4000)


class ConfirmCommand(_Command):
    type: Literal["confirm"]
    call_id: str = Field(max_length=200)
    approved: bool
    pin: str = Field("", max_length=32)


class PrivacyCommand(_Command):
    type: Literal["privacy"]
    on: bool


class SimpleCommand(_Command):
    type: Literal["cancel", "listen"]


Command = Annotated[
    TextCommand | ConfirmCommand | PrivacyCommand | SimpleCommand, Field(discriminator="type")
]
_COMMAND: TypeAdapter[TextCommand | ConfirmCommand | PrivacyCommand | SimpleCommand] = TypeAdapter(
    Command
)


class Hub:
    def __init__(self, bus: EventBus, view: HudView, resolve: Resolver) -> None:
        self._bus = bus
        self._view = view
        self._resolve = resolve
        self._clients: set[asyncio.Queue[dict[str, Any] | None]] = set()
        self._sub: Subscription | None = None
        self.last_stats: dict[str, Any] | None = None

    def start(self) -> None:
        self._sub = self._bus.subscribe("*", self._on_event, name="api.hub")

    async def aclose(self) -> None:
        if self._sub is not None:
            await self._sub.unsubscribe()
        for queue in list(self._clients):
            self._drop(queue)

    @property
    def clients(self) -> int:
        return len(self._clients)

    def set_loading(self, text: str | None) -> None:
        """Avanzamento dell'avvio ("Carico la voce…"); None = pronto."""
        self._view.loading = text
        self.broadcast(self._view.snapshot())

    async def _on_event(self, event: Event) -> None:
        wire = self._view.apply(event)
        if wire is not None:
            self.broadcast(wire, droppable=isinstance(event, AudioLevel))

    def broadcast(self, message: dict[str, Any], *, droppable: bool = False) -> None:
        if message["type"] == "stats":
            self.last_stats = message
        for queue in list(self._clients):
            if queue.qsize() < CLIENT_QUEUE:
                queue.put_nowait(message)
            elif not droppable:  # browser bloccato: si chiude, al rientro riceve lo snapshot
                self._drop(queue)

    def _drop(self, queue: asyncio.Queue[dict[str, Any] | None]) -> None:
        self._clients.discard(queue)
        queue.put_nowait(None)

    async def serve(
        self,
        send: Callable[[dict[str, Any]], Awaitable[None]],
        receive: Callable[[], Awaitable[Any]],
    ) -> None:
        """Vita di un collegamento: termina quando una delle due direzioni si chiude."""
        queue: asyncio.Queue[dict[str, Any] | None] = asyncio.Queue()
        queue.put_nowait(self._view.snapshot())  # snapshot e iscrizione senza await in mezzo
        if self.last_stats is not None:
            queue.put_nowait(self.last_stats)
        self._clients.add(queue)
        tasks = {
            asyncio.create_task(self._pump(queue, send), name="api.send"),
            asyncio.create_task(self._listen(queue, receive), name="api.receive"),
        }
        try:
            await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
        finally:
            self._clients.discard(queue)
            for task in tasks:
                task.cancel()
                with contextlib.suppress(asyncio.CancelledError, Exception):
                    await task

    async def _pump(
        self,
        queue: asyncio.Queue[dict[str, Any] | None],
        send: Callable[[dict[str, Any]], Awaitable[None]],
    ) -> None:
        while (message := await queue.get()) is not None:
            await send(message)

    async def _listen(
        self,
        queue: asyncio.Queue[dict[str, Any] | None],
        receive: Callable[[], Awaitable[Any]],
    ) -> None:
        while True:
            raw = await receive()
            try:
                error = self.handle(_COMMAND.validate_python(raw))
            except ValidationError:
                error = "comando non valido"
                log.warning("api_bad_command")
            if error is not None:
                queue.put_nowait({"type": "rejected", "reason": error})

    def handle(
        self, command: TextCommand | ConfirmCommand | PrivacyCommand | SimpleCommand
    ) -> str | None:
        """Esegue un comando; restituisce il motivo se non è possibile."""
        if self._view.loading is not None:
            return "Jarvis si sta ancora avviando"
        match command:
            case TextCommand():
                if not command.text.strip():
                    return "messaggio vuoto"
                self._bus.publish(UserTextInput(text=command.text.strip(), source="hud"))
            case ConfirmCommand():
                if not self._resolve(command.call_id, command.approved, command.pin):
                    return "richiesta scaduta o PIN errato: l'azione non è stata eseguita"
            case PrivacyCommand():
                self._bus.publish(PrivacyChanged(on=command.on))
            case SimpleCommand(type="listen"):
                if self._view.private:
                    return "modalità privata attiva: il microfono è spento"
                self._bus.publish(ListenRequested())
            case SimpleCommand():
                self._bus.publish(CancelRequested(reason="pulsante HUD"))
        return None
