"""Turni con strumenti nell'Orchestrator (T-302): ciclo, errori, limite, onestà."""

from __future__ import annotations

import asyncio
from typing import Any

from jarvis.core.bus import EventBus
from jarvis.core.contracts import ToolCall, ToolContext, ToolResult
from jarvis.core.events import (
    AssistantMessage,
    Event,
    StateChanged,
    ToolCallCompleted,
    ToolCallRequested,
)
from jarvis.core.orchestrator import Orchestrator
from jarvis.core.states import AssistantState as S
from jarvis.security.claims import is_action_claim
from jarvis.skills.registry import SkillRegistry
from jarvis.skills.router import ToolRouter
from tests.fakes import FakeContextBuilder, FakeLLM, FakeSkill


def call(tool: str = "echo", n: int = 1, **args: Any) -> ToolCall:
    return ToolCall(call_id=f"c{n}", tool=tool, args=args or {"text": "ciao"})


async def run(script: list[Any], **kw: Any) -> tuple[FakeLLM, FakeSkill, list[Event]]:
    llm, skill, bus, seen = FakeLLM(script), FakeSkill(), EventBus(), []

    async def record(ev: Event) -> None:
        seen.append(ev)

    bus.subscribe("*", record)
    router = ToolRouter(SkillRegistry([skill]))
    orch = Orchestrator(
        bus,
        llm,
        FakeContextBuilder(),
        tools=router.tools_for,
        execute_tool=router.execute,
        claim_check=is_action_claim,
        **kw,
    )
    orch.start()
    await orch.submit("ripeti ciao")
    await orch.wait_idle()
    await asyncio.sleep(0.02)
    await orch.stop()
    await bus.close()
    return llm, skill, seen


def answer(seen: list[Event]) -> str:
    return next(e.text for e in seen if isinstance(e, AssistantMessage))


async def test_single_tool_call_round_trip() -> None:
    llm, skill, seen = await run([call(), "Ecco: ciao."])
    assert skill.executed == [("echo", {"text": "ciao"})]
    assert [type(e) for e in seen if isinstance(e, ToolCallRequested | ToolCallCompleted)] == [
        ToolCallRequested,
        ToolCallCompleted,
    ]
    states = [(e.old, e.new) for e in seen if isinstance(e, StateChanged)]
    assert (S.THINKING, S.ACTING) in states and (S.ACTING, S.THINKING) in states
    second = llm.calls[1]
    assert second[-2].role == "assistant" and second[-2].tool_calls[0].tool == "echo"
    assert second[-1].role == "tool" and second[-1].content == "ciao"
    assert answer(seen) == "Ecco: ciao."


async def test_two_step_chain() -> None:
    _, skill, seen = await run([call(n=1), call(n=2, text="due"), "Fatto il secondo passo."])
    assert len(skill.executed) == 2
    assert len(llm_calls := [e for e in seen if isinstance(e, ToolCallCompleted)]) == 2
    assert all(e.result.ok for e in llm_calls)


async def test_unknown_tool_error_goes_back_to_model() -> None:
    llm, skill, _ = await run([call(tool="meteo"), "Non ho uno strumento per il meteo."])
    assert skill.executed == []
    assert llm.calls[1][-1].content.startswith("ERRORE: lo strumento 'meteo' non esiste")


async def test_call_limit_forces_final_answer() -> None:
    llm, skill, seen = await run([call(n=1), call(n=2), "Mi fermo qui."], max_tool_calls=2)
    assert len(skill.executed) == 2
    assert answer(seen) == "Mi fermo qui."
    assert "limite" in llm.calls[2][-1].content  # il modello sa che non ha più strumenti


async def test_claim_allowed_only_after_positive_result() -> None:
    _, _, seen = await run([call(), "Ho impostato tutto come richiesto."])
    assert answer(seen) == "Ho impostato tutto come richiesto."
    _, _, seen = await run([call(tool="meteo"), "Ho impostato tutto come richiesto."])
    assert answer(seen).startswith("Non posso farlo davvero")


async def test_without_executor_tool_calls_are_ignored() -> None:
    bus, llm = EventBus(), FakeLLM([call(), "Solo testo."])
    orch = Orchestrator(bus, llm, FakeContextBuilder())
    orch.start()
    await orch.submit("ciao")
    await orch.wait_idle()
    await orch.stop()
    await bus.close()
    assert len(llm.calls) == 1


async def test_executor_receives_turn_context() -> None:
    contexts: list[ToolContext] = []

    async def execute(c: ToolCall, ctx: ToolContext) -> ToolResult:
        contexts.append(ctx)
        return ToolResult(ok=True, content="x", untrusted=True)

    bus = EventBus()
    orch = Orchestrator(
        bus,
        FakeLLM([call(n=1), call(n=2), "ok"]),
        FakeContextBuilder(),
        tools=lambda _t: FakeSkill().tools(),
        execute_tool=execute,
    )
    orch.start()
    await orch.submit("ciao")
    await orch.wait_idle()
    await orch.stop()
    await bus.close()
    assert [c.untrusted_in_turn for c in contexts] == [False, True]  # T-305: alza L1 → L2


async def test_text_before_and_after_tool_is_separated() -> None:
    _, _, seen = await run([["Controllo subito.", call()], "Risposta: ciao."])
    assert answer(seen) == "Controllo subito. Risposta: ciao."


async def test_decision_pass_calls_tool_with_lean_prompt() -> None:
    llm, skill, seen = await run([call(), "NO", "Ripetuto: ciao."], decision_prompt="DECIDI")
    assert skill.executed == [("echo", {"text": "ciao"})]
    first, again, final = llm.calls  # decisione → strumento → decisione ("NO") → risposta
    assert first[0].content == again[0].content == "DECIDI" and final[0].content != "DECIDI"
    assert again[-1].role == "tool" and final[-1].role == "tool"  # entrambi vedono il risultato
    assert llm.tools[0] and llm.tools[2] is None  # la risposta parlata non riceve strumenti
    assert answer(seen) == "Ripetuto: ciao."


async def test_decision_loop_chains_two_calls() -> None:
    script = [call(n=1), call(n=2, text="due"), "NO", "Fatto, in due passi."]
    _, skill, seen = await run(script, decision_prompt="DECIDI")
    assert [a["text"] for _, a in skill.executed] == ["ciao", "due"]
    assert answer(seen) == "Fatto, in due passi."


async def test_decision_loop_stops_at_call_limit() -> None:
    script = [call(n=1), call(n=2), "Mi fermo."]
    llm, skill, seen = await run(script, decision_prompt="DECIDI", max_tool_calls=2)
    assert len(skill.executed) == 2 and len(llm.calls) == 3
    assert answer(seen) == "Mi fermo."


async def test_decision_pass_text_is_cut_and_persona_answers() -> None:
    llm, skill, seen = await run(
        ["NO, nessuno strumento.", "Ciao a lei."], decision_prompt="DECIDI"
    )
    assert skill.executed == [] and llm.closed_early == 1
    assert answer(seen) == "Ciao a lei."  # il testo del passo di decisione non esce mai


async def test_no_relevant_tool_skips_decision_pass() -> None:
    bus, llm = EventBus(), FakeLLM(["Bene, grazie."])
    router = ToolRouter(SkillRegistry([FakeSkill()]))
    orch = Orchestrator(
        bus,
        llm,
        FakeContextBuilder(),
        tools=router.tools_for,
        execute_tool=router.execute,
        decision_prompt="DECIDI",
    )
    orch.start()
    await orch.submit("come va?")
    await orch.wait_idle()
    await orch.stop()
    await bus.close()
    assert len(llm.calls) == 1 and llm.calls[0][0].content != "DECIDI"
