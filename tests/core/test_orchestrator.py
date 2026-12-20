"""Orchestrator con bus reale e FakeLLM (T-103)."""

from __future__ import annotations

import asyncio
import itertools
from collections.abc import AsyncIterator
from uuid import uuid4

import pytest

from jarvis.core.bus import EventBus
from jarvis.core.commands import is_stop_command
from jarvis.core.contracts import ChatMessage, LLMChunk, StreamDone, TextDelta, ToolSpec
from jarvis.core.errors import ExternalServiceError
from jarvis.core.events import (
    AssistantMessage,
    AssistantTextDelta,
    CancelRequested,
    ErrorOccurred,
    Event,
    PlaybackFinished,
    PlaybackStarted,
    StateChanged,
    TranscriptReady,
    UserTextInput,
)
from jarvis.core.orchestrator import FALLBACK_TEXT, Orchestrator
from jarvis.core.states import AssistantState as S
from jarvis.core.states import can_transition
from tests.fakes import FakeContextBuilder, FakeLLM


class SlowLLM(FakeLLM):
    """Una parola ogni 20 ms: lascia il tempo di annullare a metà."""

    async def stream_chat(
        self,
        messages: list[ChatMessage],
        tools: list[ToolSpec] | None = None,
        *,
        max_tokens: int = 512,
        temperature: float = 0.6,
    ) -> AsyncIterator[LLMChunk]:
        self.calls.append(list(messages))
        for i in range(30):
            await asyncio.sleep(0.02)
            yield TextDelta(text=f"p{i} ")
        yield StreamDone()


class BrokenLLM(FakeLLM):
    async def stream_chat(
        self,
        messages: list[ChatMessage],
        tools: list[ToolSpec] | None = None,
        *,
        max_tokens: int = 512,
        temperature: float = 0.6,
    ) -> AsyncIterator[LLMChunk]:
        raise ExternalServiceError("server giù", service="llm")
        yield StreamDone()  # pragma: no cover


async def setup(llm: FakeLLM) -> tuple[EventBus, Orchestrator, FakeContextBuilder, list[Event]]:
    bus = EventBus()
    seen: list[Event] = []

    async def record(ev: Event) -> None:
        seen.append(ev)

    bus.subscribe("*", record)
    ctx = FakeContextBuilder()
    orch = Orchestrator(bus, llm, ctx)
    orch.start()
    return bus, orch, ctx, seen


async def finish(bus: EventBus, orch: Orchestrator) -> None:
    await orch.wait_idle()
    await asyncio.sleep(0.01)
    await orch.stop()
    await bus.close()


def states(seen: list[Event]) -> list[tuple[S, S]]:
    return [(e.old, e.new) for e in seen if isinstance(e, StateChanged)]


def assert_valid_chain(seen: list[Event]) -> None:
    chain = states(seen)
    for (_, new), (next_old, _) in itertools.pairwise(chain):
        assert new == next_old
    assert all(can_transition(o, n) for o, n in chain)


async def test_happy_path_event_sequence() -> None:
    bus, orch, ctx, seen = await setup(FakeLLM(["Buongiorno Signore"]))
    turn = uuid4()
    bus.publish(UserTextInput(text="ciao", source="cli", turn_id=turn))
    await asyncio.sleep(0.05)
    await finish(bus, orch)
    deltas = "".join(e.text for e in seen if isinstance(e, AssistantTextDelta))
    final = [e for e in seen if isinstance(e, AssistantMessage)]
    assert deltas == "Buongiorno Signore"
    assert final[0].text == "Buongiorno Signore"
    assert final[0].turn_id == turn
    assert states(seen) == [(S.IDLE, S.THINKING), (S.THINKING, S.IDLE)]
    assert ctx.history[-1].content == "Buongiorno Signore"  # registrato dopo la risposta


async def test_transcript_starts_turn() -> None:
    bus, orch, _, seen = await setup(FakeLLM(["Sono le nove"]))
    bus.publish(TranscriptReady(text="che ore sono"))
    bus.publish(TranscriptReady(text="   "))  # vuoto: ignorato
    await asyncio.sleep(0.05)
    await finish(bus, orch)
    assert len([e for e in seen if isinstance(e, AssistantMessage)]) == 1


async def test_cancel_mid_stream() -> None:
    bus, orch, ctx, seen = await setup(SlowLLM())
    bus.publish(UserTextInput(text="racconta", source="cli"))
    await asyncio.sleep(0.1)
    bus.publish(CancelRequested(reason="stop"))
    await asyncio.sleep(0.05)
    await finish(bus, orch)
    assert not [e for e in seen if isinstance(e, AssistantMessage)]
    assert orch.state is S.IDLE
    assert len(ctx.history) == 1  # solo il system: nessun messaggio parziale salvato
    assert_valid_chain(seen)


async def test_llm_error_gives_fallback_and_idle() -> None:
    bus, orch, ctx, seen = await setup(BrokenLLM())
    bus.publish(UserTextInput(text="ciao", source="cli"))
    await asyncio.sleep(0.05)
    await finish(bus, orch)
    errors = [e for e in seen if isinstance(e, ErrorOccurred)]
    final = [e for e in seen if isinstance(e, AssistantMessage)]
    assert errors[0].module == "llm"
    assert final[0].text == FALLBACK_TEXT
    assert orch.state is S.IDLE
    assert len(ctx.history) == 1


async def test_new_input_cancels_previous_turn() -> None:
    llm = SlowLLM()
    bus, orch, ctx, seen = await setup(llm)
    bus.publish(UserTextInput(text="prima", source="cli"))
    await asyncio.sleep(0.07)
    bus.publish(UserTextInput(text="seconda", source="cli"))
    await asyncio.sleep(0.05)
    await finish(bus, orch)
    final = [e for e in seen if isinstance(e, AssistantMessage)]
    assert len(final) == 1
    assert ctx.history[1].content == "seconda"
    assert_valid_chain(seen)


async def test_busy_input_ignored_when_configured() -> None:
    bus = EventBus()
    orch = Orchestrator(bus, SlowLLM(), FakeContextBuilder(), cancel_on_new_input=False)
    orch.start()
    await orch.submit("prima")
    await orch.submit("seconda")
    assert orch.busy
    await orch.wait_idle()
    await orch.stop()
    await bus.close()


class CrashingLLM(FakeLLM):
    async def stream_chat(
        self,
        messages: list[ChatMessage],
        tools: list[ToolSpec] | None = None,
        *,
        max_tokens: int = 512,
        temperature: float = 0.6,
    ) -> AsyncIterator[LLMChunk]:
        raise RuntimeError("bug inatteso")
        yield StreamDone()  # pragma: no cover


async def test_unexpected_exception_still_returns_to_idle() -> None:
    bus, orch, _, seen = await setup(CrashingLLM())
    bus.publish(UserTextInput(text="ciao", source="cli"))
    await asyncio.sleep(0.05)
    await finish(bus, orch)
    assert orch.state is S.IDLE
    assert next(e for e in seen if isinstance(e, AssistantMessage)).text == FALLBACK_TEXT


async def test_wait_idle_propagates_caller_cancellation() -> None:
    bus, orch, _, _ = await setup(SlowLLM())
    await orch.submit("lungo")
    waiter = asyncio.create_task(orch.wait_idle())
    await asyncio.sleep(0.03)
    waiter.cancel()
    with pytest.raises(asyncio.CancelledError):
        await waiter
    assert orch.busy  # annullare chi attende non annulla il turno
    await orch.stop()
    await bus.close()


async def test_spoken_text_uses_speech_normalizer() -> None:
    bus = EventBus()
    seen: list[Event] = []

    async def record(ev: Event) -> None:
        seen.append(ev)

    bus.subscribe(AssistantMessage, record)
    orch = Orchestrator(
        bus, FakeLLM(["Sono le 16:30"]), FakeContextBuilder(), speech_text=str.upper
    )
    orch.start()
    await orch.submit("che ore sono")
    await orch.wait_idle()
    await asyncio.sleep(0.01)
    await orch.stop()
    await bus.close()
    message = next(e for e in seen if isinstance(e, AssistantMessage))
    assert message.text == "Sono le 16:30"
    assert message.spoken_text == "SONO LE 16:30"


async def test_voice_output_stays_thinking_until_playback() -> None:
    """T-209: a voce niente IDLE tra fine testo e audio; senza audio chiude PlaybackFinished."""
    bus = EventBus()
    orch = Orchestrator(bus, FakeLLM(["Ecco."]), FakeContextBuilder(), voice_output=True)
    orch.start()
    await orch.submit("ciao")
    await orch.wait_idle()
    assert orch.state is S.THINKING  # il TTS non ha ancora iniziato
    bus.publish(PlaybackStarted())
    await asyncio.sleep(0.02)
    assert orch.state is S.SPEAKING
    bus.publish(PlaybackFinished())
    await asyncio.sleep(0.02)
    assert orch.state is S.IDLE
    await orch.submit("ancora")  # risposta che non produce audio (es. errore TTS)
    await orch.wait_idle()
    bus.publish(PlaybackFinished())
    await asyncio.sleep(0.02)
    assert orch.state is S.IDLE
    await orch.stop()
    await bus.close()


@pytest.mark.parametrize(
    ("text", "stop"),
    [
        ("Basta!", True),
        ("Jarvis, stop.", True),
        ("Hey Jarvis annulla per favore", True),
        ("Lascia stare.", True),
        ("basta zucchero nel caffè?", False),
        ("Che ore sono?", False),
        ("", False),
    ],
)
def test_is_stop_command(text: str, stop: bool) -> None:
    assert is_stop_command(text) is stop


async def test_spoken_stop_cancels_without_llm_turn() -> None:
    """FR-BRN-005: "basta" mentre Jarvis pensa → annullato, nessun nuovo turno LLM."""
    llm = SlowLLM()
    bus, orch, _, seen = await setup(llm)
    await orch.submit("raccontami una storia")
    await asyncio.sleep(0.05)
    bus.publish(TranscriptReady(text="Basta!"))
    await asyncio.sleep(0.1)
    assert orch.state is S.IDLE
    assert not orch.busy
    assert any(isinstance(e, CancelRequested) for e in seen)
    assert len(llm.calls) == 1  # "Basta!" non è diventato una domanda
    await finish(bus, orch)


async def test_honesty_guard_replaces_claim_without_tool_result() -> None:
    """T-300: "Ho impostato la sveglia" senza strumenti non arriva né all'utente né alla storia."""
    from jarvis.security.claims import is_action_claim  # noqa: PLC0415 (solo per questo test)

    bus, ctx, seen = EventBus(), FakeContextBuilder(), []

    async def record(ev: Event) -> None:
        seen.append(ev)

    bus.subscribe("*", record)
    orch = Orchestrator(
        bus, FakeLLM(["Ho impostato la sveglia alle 7, Signore."]), ctx, claim_check=is_action_claim
    )
    orch.start()
    await orch.submit("svegliami alle 7")
    await orch.wait_idle()
    await asyncio.sleep(0.02)
    await finish(bus, orch)
    message = next(e for e in seen if isinstance(e, AssistantMessage))
    spoken = "".join(e.text for e in seen if isinstance(e, AssistantTextDelta))
    assert "impostato" not in message.text and "impostato" not in spoken
    assert message.text.startswith("Non posso farlo davvero")
    assert "impostato" not in ctx.history[-1].content
