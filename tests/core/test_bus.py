"""EventBus: ordine, isolamento, sottoscrittori lenti, unsubscribe, close (T-102)."""

from __future__ import annotations

import asyncio
import time
from uuid import uuid4

import pytest

from jarvis.core.bus import EventBus
from jarvis.core.events import AssistantTextDelta, ErrorOccurred, Event, UserTextInput


async def _settle() -> None:
    for _ in range(5):
        await asyncio.sleep(0)


async def test_order_preserved_per_subscriber() -> None:
    bus = EventBus()
    got: list[str] = []

    async def handler(ev: AssistantTextDelta) -> None:
        got.append(ev.text)

    bus.subscribe(AssistantTextDelta, handler)
    for i in range(50):
        bus.publish(AssistantTextDelta(text=str(i)))
    await bus.close()
    assert got == [str(i) for i in range(50)]


async def test_type_filter_and_wildcard() -> None:
    bus = EventBus()
    typed: list[Event] = []
    every: list[Event] = []

    async def on_text(ev: UserTextInput) -> None:
        typed.append(ev)

    async def on_all(ev: Event) -> None:
        every.append(ev)

    bus.subscribe(UserTextInput, on_text)
    bus.subscribe("*", on_all)
    bus.publish(UserTextInput(text="ciao", source="cli"))
    bus.publish(AssistantTextDelta(text="x"))
    await bus.close()
    assert len(typed) == 1
    assert len(every) == 2


async def test_failing_handler_does_not_stop_others() -> None:
    bus = EventBus()
    ok: list[str] = []
    errors: list[ErrorOccurred] = []
    turn = uuid4()

    async def broken(ev: AssistantTextDelta) -> None:
        raise ValueError("boom")

    async def good(ev: AssistantTextDelta) -> None:
        ok.append(ev.text)

    async def on_error(ev: ErrorOccurred) -> None:
        errors.append(ev)

    bus.subscribe(AssistantTextDelta, broken, name="broken")
    bus.subscribe(AssistantTextDelta, good)
    bus.subscribe(ErrorOccurred, on_error)
    bus.publish(AssistantTextDelta(text="a", turn_id=turn))
    bus.publish(AssistantTextDelta(text="b", turn_id=turn))
    await _settle()
    await bus.close()
    assert ok == ["a", "b"]
    assert len(errors) == 2
    assert errors[0].module == "broken"
    assert errors[0].recoverable
    assert errors[0].turn_id == turn


async def test_slow_subscriber_does_not_slow_publish() -> None:
    bus = EventBus(queue_size=4, put_timeout_s=5)
    fast: list[str] = []

    async def slow(ev: AssistantTextDelta) -> None:
        await asyncio.sleep(0.05)

    async def quick(ev: AssistantTextDelta) -> None:
        fast.append(ev.text)

    bus.subscribe(AssistantTextDelta, slow)
    bus.subscribe(AssistantTextDelta, quick)
    start = time.perf_counter()
    for i in range(20):
        bus.publish(AssistantTextDelta(text=str(i)))
    assert time.perf_counter() - start < 0.05
    await asyncio.sleep(0.05)
    assert len(fast) == 20
    await bus.close(timeout_s=0.1)


async def test_droppable_events_drop_oldest() -> None:
    bus = EventBus(queue_size=2, droppable=(AssistantTextDelta,))
    got: list[str] = []
    gate = asyncio.Event()

    async def blocked(ev: AssistantTextDelta) -> None:
        await gate.wait()
        got.append(ev.text)

    bus.subscribe(AssistantTextDelta, blocked)
    bus.publish(AssistantTextDelta(text="0"))
    await _settle()  # "0" è in mano all'handler
    for i in range(1, 6):
        bus.publish(AssistantTextDelta(text=str(i)))
    gate.set()
    await bus.close()
    assert got == ["0", "4", "5"]


async def test_unsubscribe_stops_delivery() -> None:
    bus = EventBus()
    got: list[str] = []

    async def handler(ev: AssistantTextDelta) -> None:
        got.append(ev.text)

    sub = bus.subscribe(AssistantTextDelta, handler)
    bus.publish(AssistantTextDelta(text="a"))
    await _settle()
    await sub.unsubscribe()
    bus.publish(AssistantTextDelta(text="b"))
    await bus.close()
    assert got == ["a"]


async def test_close_drains_and_stops_tasks() -> None:
    bus = EventBus()
    got: list[str] = []

    async def handler(ev: AssistantTextDelta) -> None:
        got.append(ev.text)

    bus.subscribe(AssistantTextDelta, handler)
    for i in range(10):
        bus.publish(AssistantTextDelta(text=str(i)))
    await bus.close()
    assert len(got) == 10
    bus.publish(AssistantTextDelta(text="late"))  # ignorato, nessuna eccezione
    assert not [t for t in asyncio.all_tasks() if t.get_name().startswith("bus:")]
    with pytest.raises(RuntimeError):
        bus.subscribe(AssistantTextDelta, handler)


@pytest.mark.slow
async def test_ten_thousand_events_under_one_second() -> None:
    bus = EventBus(queue_size=256)
    count = 0
    done = asyncio.Event()

    async def handler(ev: AssistantTextDelta) -> None:
        nonlocal count
        count += 1
        if count == 10_000:
            done.set()

    bus.subscribe(AssistantTextDelta, handler)
    start = time.perf_counter()
    for i in range(10_000):
        bus.publish(AssistantTextDelta(text=str(i)))
    await asyncio.wait_for(done.wait(), 5)
    elapsed = time.perf_counter() - start
    await bus.close()
    assert elapsed < 1.0
