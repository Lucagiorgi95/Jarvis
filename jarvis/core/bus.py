"""EventBus asyncio in-process: publish non bloccante, una coda e un task per sottoscrittore.

Garanzie: ordine preservato per sottoscrittore; un handler lento o difettoso non rallenta
`publish` né gli altri sottoscrittori; un'eccezione diventa `ErrorOccurred(recoverable=True)`.
"""

from __future__ import annotations

import asyncio
import contextlib
from collections import deque
from collections.abc import Awaitable, Callable
from typing import Any, Literal, TypeVar

import structlog

from jarvis.core.events import ErrorOccurred, Event

log = structlog.get_logger(__name__)

E = TypeVar("E", bound=Event)
Handler = Callable[[Any], Awaitable[None]]


class Subscription:
    """Handle restituito da `subscribe`; `unsubscribe()` ferma la consegna."""

    def __init__(self, bus: EventBus, sub: _Subscriber) -> None:
        self._bus = bus
        self._sub = sub

    @property
    def name(self) -> str:
        return self._sub.name

    async def unsubscribe(self) -> None:
        await self._bus._remove(self._sub)


class _Subscriber:
    def __init__(
        self, name: str, event_type: type[Event] | None, handler: Handler, queue_size: int
    ) -> None:
        self.name = name
        self.event_type = event_type
        self.handler = handler
        self.queue: asyncio.Queue[Event] = asyncio.Queue(maxsize=queue_size)
        self.pending: deque[Event] = deque()  # overflow ordinato quando la coda è piena
        self.task: asyncio.Task[None] | None = None
        self.drainer: asyncio.Task[None] | None = None

    def wants(self, event: Event) -> bool:
        return self.event_type is None or isinstance(event, self.event_type)


class EventBus:
    """Publish/subscribe tipizzato. Usare dentro un event loop attivo."""

    def __init__(
        self,
        *,
        queue_size: int = 256,
        put_timeout_s: float = 0.5,
        droppable: tuple[type[Event], ...] = (),
        log_events: bool = True,
    ) -> None:
        self._queue_size = queue_size
        self._put_timeout_s = put_timeout_s
        self._droppable = droppable
        self._log_events = log_events
        self._subs: list[_Subscriber] = []
        self._closed = False

    def subscribe(
        self,
        event_type: type[E] | Literal["*"],
        handler: Callable[[E], Awaitable[None]],
        *,
        name: str | None = None,
    ) -> Subscription:
        """Registra `handler` per un tipo di evento (sottoclassi incluse) o per tutti ("*")."""
        if self._closed:
            raise RuntimeError("EventBus chiuso")
        etype = None if event_type == "*" else event_type
        sub = _Subscriber(
            name or getattr(handler, "__qualname__", "handler"), etype, handler, self._queue_size
        )
        sub.task = asyncio.create_task(self._consume(sub), name=f"bus:{sub.name}")
        self._subs.append(sub)
        return Subscription(self, sub)

    def publish(self, event: Event) -> None:
        """Consegna non bloccante a tutti i sottoscrittori interessati."""
        if self._closed:
            log.warning("bus_publish_after_close", event_type=type(event).__name__)
            return
        if self._log_events:
            log.debug("bus_event", event_type=type(event).__name__, turn_id=str(event.turn_id))
        for sub in self._subs:
            if sub.wants(event):
                self._offer(sub, event)

    def _offer(self, sub: _Subscriber, event: Event) -> None:
        if not sub.pending:
            try:
                sub.queue.put_nowait(event)
                return
            except asyncio.QueueFull:
                if isinstance(event, self._droppable):
                    sub.queue.get_nowait()  # scarta il più vecchio
                    sub.queue.task_done()
                    sub.queue.put_nowait(event)
                    log.warning("bus_dropped_oldest", subscriber=sub.name)
                    return
        sub.pending.append(event)
        if sub.drainer is None or sub.drainer.done():
            sub.drainer = asyncio.create_task(self._drain(sub))

    async def _drain(self, sub: _Subscriber) -> None:
        while sub.pending:
            event = sub.pending[0]
            try:
                await asyncio.wait_for(sub.queue.put(event), self._put_timeout_s)
            except TimeoutError:
                log.error(
                    "bus_subscriber_stuck", subscriber=sub.name, event_type=type(event).__name__
                )
            sub.pending.popleft()

    async def _consume(self, sub: _Subscriber) -> None:
        while True:
            event = await sub.queue.get()
            try:
                await sub.handler(event)
            except asyncio.CancelledError:
                raise
            except Exception as exc:  # isolamento: un handler difettoso non ferma il bus
                log.error("bus_handler_failed", subscriber=sub.name, error=repr(exc))
                if not isinstance(event, ErrorOccurred):
                    self.publish(
                        ErrorOccurred(
                            module=sub.name,
                            message=repr(exc),
                            recoverable=True,
                            turn_id=event.turn_id,
                        )
                    )
            finally:
                sub.queue.task_done()

    async def _remove(self, sub: _Subscriber) -> None:
        if sub in self._subs:
            self._subs.remove(sub)
        for task in (sub.drainer, sub.task):
            if task is not None:
                task.cancel()
                with contextlib.suppress(asyncio.CancelledError):
                    await task

    async def close(self, timeout_s: float = 2.0) -> None:
        """Smette di accettare eventi, consegna quelli in coda (entro il timeout), chiude i task."""
        self._closed = True

        async def drained(sub: _Subscriber) -> None:
            if sub.drainer is not None:
                await sub.drainer  # prima l'overflow, poi la coda
            await sub.queue.join()

        with contextlib.suppress(TimeoutError):
            await asyncio.wait_for(asyncio.gather(*(drained(s) for s in self._subs)), timeout_s)
        for sub in list(self._subs):
            await self._remove(sub)
