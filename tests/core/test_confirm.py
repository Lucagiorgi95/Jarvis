"""Conferme L2/L3 attraverso l'Orchestrator (T-303, FR-SEC-002)."""

from __future__ import annotations

import asyncio
from typing import Any

import pytest

from jarvis.core.bus import EventBus
from jarvis.core.config import SecuritySection
from jarvis.core.confirm import parse_yes_no
from jarvis.core.contracts import PermissionLevel, ToolCall
from jarvis.core.events import (
    ConfirmationRequired,
    ConfirmationResolved,
    Event,
    SpeakRequest,
    StateChanged,
)
from jarvis.core.orchestrator import Orchestrator
from jarvis.core.states import AssistantState as S
from jarvis.security.gate import PolicyGate
from jarvis.skills.registry import SkillRegistry
from jarvis.skills.router import ToolRouter
from tests.fakes import FakeContextBuilder, FakeLLM, FakeSkill


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Sì", True),
        ("sì, procedi", True),
        ("Va bene", True),
        ("ok Jarvis", True),
        ("No", False),
        ("no grazie", False),
        ("non farlo", False),
        ("aspetta", False),
        ("boh", None),
        ("", None),
        ("cosa?", None),
    ],
)
def test_parse_yes_no(text: str, expected: bool | None) -> None:
    assert parse_yes_no(text) is expected


def echo(n: int, text: str = "ciao") -> ToolCall:
    return ToolCall(call_id=f"c{n}", tool="echo", args={"text": text})


class Rig:
    def __init__(self, script: list[Any], timeout_s: float = 2.0) -> None:
        self.bus, self.skill = EventBus(), FakeSkill(level=PermissionLevel.L2)
        self.seen: list[Event] = []
        self.question = asyncio.Event()
        router = ToolRouter(SkillRegistry([self.skill]), gate=PolicyGate(SecuritySection()))
        self.orch = Orchestrator(
            self.bus,
            FakeLLM(script),
            FakeContextBuilder(),
            tools=router.tools_for,
            execute_tool=router.execute,
            confirm_timeout_s=timeout_s,
        )
        router.use_confirmer(self.orch.confirmations.request)

        async def keep(ev: Event) -> None:
            self.seen.append(ev)
            if isinstance(ev, ConfirmationRequired):
                self.question.set()

        self.bus.subscribe("*", keep)
        self.orch.start()

    async def asked(self) -> None:
        async with asyncio.timeout(2):
            await self.question.wait()
        self.question.clear()

    async def close(self) -> None:
        await self.orch.wait_idle()
        await asyncio.sleep(0.02)
        await self.orch.stop()
        await self.bus.close()

    def of(self, kind: type[Event]) -> list[Any]:
        return [e for e in self.seen if isinstance(e, kind)]


async def test_approved_confirmation_runs_the_action() -> None:
    rig = Rig([echo(1), "Ripetuto."])
    await rig.orch.submit("ripeti ciao")
    await rig.asked()
    assert rig.orch.state is S.AWAITING_CONFIRMATION
    await rig.orch.submit("sì")
    await rig.close()
    assert rig.skill.executed == [("echo", {"text": "ciao"})]
    assert (
        rig.of(ConfirmationRequired)[0].summary
        == "Procedo? Ripete il testo: ciao. Risponda sì o no."
    )
    assert rig.of(SpeakRequest)  # a voce la domanda viene pronunciata
    assert rig.of(ConfirmationResolved)[0].approved
    states = [(e.old, e.new) for e in rig.of(StateChanged)]
    assert (S.ACTING, S.AWAITING_CONFIRMATION) in states
    assert (S.AWAITING_CONFIRMATION, S.ACTING) in states


async def test_denied_confirmation_skips_the_action() -> None:
    rig = Rig([echo(1), "Come desidera, non lo faccio."])
    await rig.orch.submit("ripeti ciao")
    await rig.asked()
    await rig.orch.submit("no")
    await rig.close()
    assert rig.skill.executed == []
    assert not rig.of(ConfirmationResolved)[0].approved


async def test_timeout_cancels_the_action() -> None:
    rig = Rig([echo(1), "Annullato."], timeout_s=0.05)
    await rig.orch.submit("ripeti ciao")
    await rig.close()
    assert rig.skill.executed == [] and rig.of(ConfirmationResolved) == []


async def test_one_confirmation_covers_one_call_only() -> None:
    rig = Rig([[echo(1), echo(2, "altro")], "Fatto il primo."], timeout_s=0.3)
    await rig.orch.submit("ripeti ciao")
    await rig.asked()
    await rig.orch.submit("sì")  # vale solo per c1; c2 (argomenti diversi) chiede di nuovo
    await rig.close()
    assert rig.skill.executed == [("echo", {"text": "ciao"})]
    assert [e.call_id for e in rig.of(ConfirmationRequired)] == ["c1", "c2"]


async def test_answer_without_pending_confirmation_is_a_normal_turn() -> None:
    rig = Rig(["Bene."])
    await rig.orch.submit("sì")
    await rig.close()
    assert rig.of(ConfirmationResolved) == []
