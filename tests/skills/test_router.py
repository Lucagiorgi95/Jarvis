"""ToolRouter (T-302): validazione, permessi, timeout, retry, scelta degli strumenti."""

from __future__ import annotations

import asyncio
from typing import Any
from uuid import uuid4

import pytest

from jarvis.core.contracts import (
    Decision,
    PermissionLevel,
    ToolCall,
    ToolContext,
    ToolResult,
    ToolSpec,
)
from jarvis.core.errors import ExternalServiceError
from jarvis.skills.registry import SkillRegistry
from jarvis.skills.router import ToolRouter
from tests.fakes import FakeSkill

CTX = ToolContext(turn_id=uuid4())
PARAMS = {"type": "object", "properties": {"text": {"type": "string"}}}


class ScriptedSkill:
    """Strumento `act` che esegue `behaviour` (eccezioni, attese) e conta i tentativi."""

    name = "scripted"

    def __init__(self, behaviour: Any, *, idempotent: bool = True, level: int = 0) -> None:
        self.behaviour, self.attempts = behaviour, 0
        self.spec = ToolSpec(
            name="act",
            description="azione di prova",
            parameters=PARAMS,
            level=PermissionLevel(level),
            idempotent=idempotent,
            timeout_s=0.05,
        )

    def tools(self) -> list[ToolSpec]:
        return [self.spec]

    async def execute(self, tool: str, args: dict[str, Any], ctx: ToolContext) -> ToolResult:
        self.attempts += 1
        if isinstance(self.behaviour, BaseException):
            raise self.behaviour
        if self.behaviour == "slow":
            await asyncio.sleep(1)
        return ToolResult(ok=True, content="fatto")


def act(**args: Any) -> ToolCall:
    return ToolCall(call_id="c1", tool="act", args=args)


async def test_valid_call_runs() -> None:
    router = ToolRouter(SkillRegistry([FakeSkill()]))
    result = await router.execute(ToolCall(call_id="c", tool="echo", args={"text": "hi"}), CTX)
    assert result == ToolResult(ok=True, content="hi")


async def test_invalid_args_never_reach_skill() -> None:
    skill = ScriptedSkill("ok")
    result = await ToolRouter(SkillRegistry([skill])).execute(act(text=3), CTX)
    assert not result.ok and "deve essere di tipo string" in (result.error or "")
    assert skill.attempts == 0


@pytest.mark.parametrize(("idempotent", "attempts"), [(True, 2), (False, 1)])
async def test_timeout_retried_only_if_idempotent(idempotent: bool, attempts: int) -> None:
    skill = ScriptedSkill("slow", idempotent=idempotent)
    result = await ToolRouter(SkillRegistry([skill])).execute(act(), CTX)
    assert not result.ok and "tempo scaduto" in (result.error or "")
    assert skill.attempts == attempts


async def test_unrecoverable_service_error_not_retried() -> None:
    skill = ScriptedSkill(ExternalServiceError("servizio giù", service="x", recoverable=False))
    result = await ToolRouter(SkillRegistry([skill])).execute(act(), CTX)
    assert result.error == "servizio giù" and skill.attempts == 1


async def test_skill_crash_becomes_readable_error() -> None:
    result = await ToolRouter(SkillRegistry([ScriptedSkill(ValueError("bug"))])).execute(act(), CTX)
    assert result.error == "errore interno dello strumento"


async def test_without_gate_l2_is_refused() -> None:
    skill = ScriptedSkill("ok", level=2)
    result = await ToolRouter(SkillRegistry([skill])).execute(act(), CTX)
    assert not result.ok and "conferma" in (result.error or "") and skill.attempts == 0


class Gate:
    def __init__(self, verdict: str) -> None:
        self.verdict = verdict

    async def check(self, call: ToolCall, spec: ToolSpec, ctx: ToolContext) -> Decision:
        return Decision(verdict=self.verdict, level=spec.level, reason="regola di prova")  # type: ignore[arg-type]


@pytest.mark.parametrize(
    ("verdict", "approve", "ok"),
    [
        ("allow", None, True),
        ("deny", None, False),
        ("confirm", None, False),
        ("confirm", True, True),
        ("confirm", False, False),
    ],
)
async def test_gate_decisions(verdict: str, approve: bool | None, ok: bool) -> None:
    async def confirm(call: ToolCall, spec: ToolSpec, decision: Decision) -> bool:
        return bool(approve)

    router = ToolRouter(
        SkillRegistry([ScriptedSkill("ok", level=2)]),
        gate=Gate(verdict),
        confirm=confirm if approve is not None else None,
    )
    assert (await router.execute(act(), CTX)).ok is ok


class Home(FakeSkill):
    name = "home"

    def tools(self) -> list[ToolSpec]:
        def spec(name: str, description: str) -> ToolSpec:
            return ToolSpec(
                name=name, description=description, parameters=PARAMS, level=PermissionLevel.L0
            )

        return [
            spec("set_timer", "Avvia un timer o un avviso tra N minuti"),
            spec("set_light", "Accende o spegne la luce di una stanza"),
            spec("get_weather", "Meteo e previsioni del tempo in una città"),
        ]


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Metti un timer di 10 minuti", ["set_timer"]),
        ("Avvisami tra 20 minuti", ["set_timer"]),
        ("Accendi la luce in cucina", ["set_light"]),
        ("Spegni la luce della camera", ["set_light"]),
        ("Che tempo fa a Milano?", ["get_weather"]),
        ("Ciao, come va?", []),
        ("Quanto fa 12 per 4?", []),
        ("Raccontami una curiosità sul mare", []),
    ],
)
def test_tools_for_offers_only_relevant_tools(text: str, expected: list[str]) -> None:
    router = ToolRouter(SkillRegistry([Home()]))
    assert [t.name for t in router.tools_for(text)] == expected


def test_tools_for_caps_at_top_k_in_registration_order() -> None:
    router = ToolRouter(SkillRegistry([Home()]), top_k=2)
    chosen = [t.name for t in router.tools_for("timer, luce e tempo a Roma")]
    assert chosen == ["set_timer", "set_light"]
