"""Dati inventati dal modello (T-306): la chiamata non parte e la richiesta resta in sospeso."""

from __future__ import annotations

from typing import Any

import pytest

from evals.m3.lab import LabSkill
from jarvis.core.bus import EventBus
from jarvis.core.config import JarvisConfig
from jarvis.core.contracts import ToolCall, ToolSpec
from jarvis.core.grounding import invented_args
from jarvis.core.orchestrator import Orchestrator
from jarvis.skills.builtin.reminder import create
from jarvis.skills.registry import SkillDeps, SkillRegistry
from jarvis.skills.router import ToolRouter
from tests.fakes import FakeContextBuilder, FakeLLM

TOOLS: dict[str, ToolSpec] = {t.name: t for t in LabSkill().tools()}


def invented(tool: str, said: str, context: str = "", **args: Any) -> bool:
    call = ToolCall(call_id="c", tool=tool, args=args)
    return bool(invented_args(call, TOOLS[tool], said, context))


@pytest.mark.parametrize(
    ("said", "expected"),
    [
        ("Porta il volume a 40", False),
        ("Volume a quaranta", False),
        ("Metti il volume a metà", False),
        ("Regola il volume", True),
        ("Regola il volume\n[ora: domenica 20 dicembre 2026, 17:28]", True),  # nota, non utente
    ],
)
def test_numbers(said: str, expected: bool) -> None:
    assert invented("set_volume", said, level="40") is expected


def test_names_must_be_said_and_not_generic() -> None:
    assert not invented("open_app", "Apri il programma Spotify", name="Spotify")
    assert invented("open_app", "Apri il programma", name="Spotify")
    assert invented("open_app", "Apri il programma", name="programma")  # solo il tipo di cosa
    assert invented("set_light", "Accendi la luce", room="salotto", state="accesa")
    assert not invented("set_light", "Spegnila", "Accendi la luce in cucina", room="cucina")


def test_times_accept_days_and_hours() -> None:
    args = {"title": "cena con Anna", "when": "x"}
    assert not invented("create_event", "Segna la cena con Anna venerdì", **args)
    assert not invented("create_event", "Cena con Anna all'una", **args)
    assert invented("create_event", "Segna la cena con Anna", **args)


async def test_missing_data_is_asked_then_the_short_answer_completes_the_request() -> None:
    """ "Accendi la luce" → domanda → "in cucina" → eseguita, anche se "cucina" da sola non
    richiama nessuno strumento."""

    def light(n: int, room: str) -> ToolCall:
        return ToolCall(call_id=f"c{n}", tool="set_light", args={"room": room, "state": "accesa"})

    lab, bus = LabSkill(), EventBus()
    llm = FakeLLM([light(1, "salotto"), "In quale stanza?", light(2, "cucina"), "NO", "Accesa."])
    router = ToolRouter(SkillRegistry([lab]))
    orch = Orchestrator(
        bus,
        llm,
        FakeContextBuilder(),
        tools=router.tools_for,
        execute_tool=router.execute,
        decision_prompt="decidi",
    )
    await orch.submit("Accendi la luce")
    await orch.wait_idle()
    assert lab.executed == []
    assert len(llm.calls) == 2  # bloccata: nessun secondo tentativo, subito la domanda
    assert "Chiedilo ora" in next(m.content for m in llm.calls[1] if m.role == "tool")
    assert router.tools_for("in cucina") == []
    await orch.submit("in cucina")
    await orch.wait_idle()
    assert lab.executed == ["set_light"]
    await orch.stop()
    await bus.close()


async def test_tool_reporting_missing_data_stops_the_loop() -> None:
    reminder, bus = create(JarvisConfig(), SkillDeps()), EventBus()
    bad = ToolCall(call_id="c1", tool="add_reminder", args={"text": "comprare il latte"})
    llm = FakeLLM([bad, "Quando?"])
    router = ToolRouter(SkillRegistry([reminder]))
    orch = Orchestrator(
        bus,
        llm,
        FakeContextBuilder(),
        tools=router.tools_for,
        execute_tool=router.execute,
        decision_prompt="decidi",
    )
    await orch.submit("Ricordami di comprare il latte")
    await orch.wait_idle()
    assert len(llm.calls) == 2  # niente nuovi tentativi con un orario inventato
    await orch.stop()
    await bus.close()
