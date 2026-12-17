"""Skill di base clock, calc, timer (T-304a, FR-TOOL-005/008, UAT-2 senza riavvio)."""

from __future__ import annotations

import asyncio
from datetime import datetime
from typing import Any
from uuid import uuid4

import pytest

from jarvis.core.bus import EventBus
from jarvis.core.config import SecuritySection, load
from jarvis.core.contracts import ToolCall, ToolContext
from jarvis.core.events import AssistantMessage, Event, SpeakRequest
from jarvis.core.orchestrator import Orchestrator
from jarvis.security.gate import PolicyGate
from jarvis.skills.builtin.calc import CalcError, evaluate, format_number
from jarvis.skills.builtin.clock import ClockSkill
from jarvis.skills.builtin.timer import TimerSkill, spoken_duration
from jarvis.skills.registry import SkillDeps, load_registry
from jarvis.skills.router import ToolRouter
from tests.fakes import FakeContextBuilder, FakeLLM

CTX = ToolContext(turn_id=uuid4())
NOW = datetime(2026, 12, 17, 17, 29)


async def test_clock_says_weekday_date_and_time() -> None:
    result = await ClockSkill(SkillDeps(now=lambda: NOW)).execute("get_datetime", {}, CTX)
    assert result.content == "giovedì 17 dicembre 2026, ore 17:29"


@pytest.mark.parametrize(
    ("expr", "value"),
    [
        ("12*4", "48"),
        ("12 per 4", "48"),
        ("20% di 150", "30"),
        ("10 / 4", "2,5"),
        ("2^10", "1024"),
        ("radice di 2", "1,414214"),
        ("1.000 + 1", "1001"),
        ("3,5 * 2", "7"),
        ("-(2 + 3) * 2", "-10"),
        ("7 diviso 2", "3,5"),
        ("sqrt(16)", "4"),
    ],
)
def test_calc_expressions(expr: str, value: str) -> None:
    assert format_number(evaluate(expr)) == value


@pytest.mark.parametrize(
    ("expr", "error"),
    [
        ("1/0", "divisione per zero"),
        ("__import__('os')", "espressione non valida"),
        ("9**999", "potenza troppo grande"),
        ("open('x')", "espressione non valida"),
        ("2 +", "espressione non valida"),
        ("sqrt(-1)", "operazione non definita"),
    ],
)
def test_calc_rejects_unsafe_or_invalid(expr: str, error: str) -> None:
    with pytest.raises(CalcError, match=error):
        evaluate(expr)


def test_spoken_duration() -> None:
    assert spoken_duration(90) == "1 minuto e 30 secondi"
    assert spoken_duration(3600) == "1 ora"
    assert spoken_duration(600) == "10 minuti"


async def timer_rig() -> tuple[TimerSkill, list[Event], EventBus]:
    bus, seen = EventBus(), []

    async def keep(ev: Event) -> None:
        seen.append(ev)

    bus.subscribe(SpeakRequest, keep)
    return TimerSkill(SkillDeps(bus=bus, now=lambda: NOW), "Signore"), seen, bus


async def test_timer_rings_with_spoken_alert() -> None:
    timer, seen, bus = await timer_rig()
    started = await timer.execute("start_timer", {"seconds": 1, "label": "Pasta"}, CTX)
    assert started.ok and started.content == "timer pasta di 1 secondo avviato: suona alle 17:29"
    await asyncio.sleep(1.1)
    await bus.close()
    assert [e.text for e in seen] == ["Signore, il timer pasta di 1 secondo è scaduto."]  # type: ignore[attr-defined]


async def test_timer_list_and_cancel() -> None:
    timer, seen, bus = await timer_rig()
    await timer.execute("start_timer", {"minutes": 10, "label": "pasta"}, CTX)
    await timer.execute("start_timer", {"minutes": 3}, CTX)
    listed = (await timer.execute("list_timers", {}, CTX)).content
    assert "pasta: mancano 9 minuti e 59 secondi" in listed or "pasta: mancano 10 minuti" in listed
    assert (await timer.execute("cancel_timer", {"label": "pasta"}, CTX)).ok
    assert not (await timer.execute("cancel_timer", {"label": "pasta"}, CTX)).ok
    await timer.aclose()
    assert (await timer.execute("list_timers", {}, CTX)).content == "nessun timer attivo"
    await bus.close()
    assert seen == []


@pytest.mark.parametrize("args", [{}, {"minutes": 0}, {"minutes": 2000}])
async def test_timer_rejects_bad_durations(args: dict[str, Any]) -> None:
    timer, _, bus = await timer_rig()
    assert not (await timer.execute("start_timer", args, CTX)).ok
    await bus.close()


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Che ore sono?", {"get_datetime"}),
        ("Che giorno è oggi?", {"get_datetime"}),
        ("Quanto fa 1234 per 56?", {"calculate"}),
        ("Metti un timer di 10 minuti", {"start_timer"}),
        ("Avvisami tra 20 minuti", {"start_timer"}),
        ("Annulla il timer della pasta", {"cancel_timer"}),
        ("Raccontami una curiosità sul mare", set()),
    ],
)
def test_router_picks_base_skills(text: str, expected: set[str]) -> None:
    cfg = load()
    skills = cfg.skills.model_copy(update={"enabled": ["clock", "calc", "timer"]})
    router = ToolRouter(load_registry(cfg.model_copy(update={"skills": skills})))
    chosen = {t.name for t in router.tools_for(text)}
    assert expected <= chosen and (expected or not chosen)


async def test_uat2_timer_by_request_then_alert() -> None:
    """UAT-2 (senza riavvio, M4): richiesta → strumento L1 → risposta → avviso alla scadenza."""
    bus, seen = EventBus(), []

    async def keep(ev: Event) -> None:
        seen.append(ev)

    bus.subscribe("*", keep)
    registry = load_registry(load(), SkillDeps(bus=bus))
    router = ToolRouter(registry, gate=PolicyGate(SecuritySection()))
    call = ToolCall(call_id="c1", tool="start_timer", args={"seconds": 1, "label": "pasta"})
    orch = Orchestrator(
        bus,
        FakeLLM([call, "NO", "Timer per la pasta avviato, Signore."]),
        FakeContextBuilder(),
        tools=router.tools_for,
        execute_tool=router.execute,
        decision_prompt="DECIDI",
    )
    orch.start()
    await orch.submit("Imposta un timer di 1 secondo per la pasta")
    await orch.wait_idle()
    await asyncio.sleep(1.2)
    await orch.stop()
    await registry.aclose()
    await bus.close()
    assert [e.text for e in seen if isinstance(e, AssistantMessage)] == [
        "Timer per la pasta avviato, Signore."
    ]
    assert [e.text for e in seen if isinstance(e, SpeakRequest)] == [
        "Signore, il timer pasta di 1 secondo è scaduto."
    ]


def test_decision_window_is_anchored_to_turn_start() -> None:
    from jarvis.core.contracts import ChatMessage as M  # noqa: PLC0415
    from jarvis.core.tool_loop import decision_messages  # noqa: PLC0415

    history = [M(role="system", content="persona")] + [
        M(role="user" if i % 2 == 0 else "assistant", content=str(i)) for i in range(7)
    ]
    first = decision_messages("DECIDI", history, anchor=len(history))
    turn = [*history, M(role="assistant", content="", tool_calls=()), M(role="tool", content="x")]
    second = decision_messages("DECIDI", turn, anchor=len(history))
    assert second[: len(first)] == first  # estensione: la cache del passo precedente vale
    assert [m.content for m in first] == ["DECIDI", "4", "5", "6"]
