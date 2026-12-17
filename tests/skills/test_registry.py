"""Registro delle skill e validazione degli schemi (T-301)."""

from __future__ import annotations

from typing import Any
from uuid import uuid4

import pytest

from jarvis.core.config import load
from jarvis.core.contracts import PermissionLevel, ToolContext, ToolSpec
from jarvis.core.errors import ConfigError
from jarvis.skills.registry import SkillRegistry, available, load_registry
from jarvis.skills.schema import args_errors, schema_errors
from tests.fakes import FakeSkill

SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "minutes": {"type": "integer", "minimum": 1, "maximum": 600},
        "label": {"type": "string"},
        "unit": {"type": "string", "enum": ["min", "s"]},
    },
    "required": ["minutes"],
}


def cfg_with(enabled: list[str]):  # type: ignore[no-untyped-def]
    cfg = load()
    return cfg.model_copy(update={"skills": cfg.skills.model_copy(update={"enabled": enabled})})


def test_builtin_skill_enabled_only_from_config() -> None:
    assert "ping" in available()
    assert len(load_registry(cfg_with([]))) == 0
    registry = load_registry(cfg_with(["ping"]))
    assert [t.name for t in registry.tools()] == ["ping"]


async def test_enabled_skill_executes() -> None:
    skill, spec = load_registry(cfg_with(["ping"])).get("ping") or (None, None)
    assert skill is not None and spec is not None
    result = await skill.execute("ping", {"note": "ok"}, ToolContext(turn_id=uuid4()))
    assert result.ok and result.content == "pong ok"


def test_unknown_skill_is_config_error() -> None:
    with pytest.raises(ConfigError, match="skill sconosciuta 'meteo'") as err:
        load_registry(cfg_with(["meteo"]))
    assert err.value.key == "skills.enabled"


def test_duplicate_tool_names_rejected() -> None:
    with pytest.raises(ConfigError, match="'echo'"):
        SkillRegistry([FakeSkill(), FakeSkill()])


def test_invalid_schema_rejected_at_startup() -> None:
    class BadSkill(FakeSkill):
        def tools(self) -> list[ToolSpec]:
            bad = {"type": "object", "properties": {"x": {"type": "date"}}}
            return [ToolSpec(name="bad", description="x", parameters=bad, level=PermissionLevel.L0)]

    with pytest.raises(ConfigError, match="schema di 'bad'"):
        SkillRegistry([BadSkill()])


def test_tools_order_is_stable() -> None:
    registry = SkillRegistry([FakeSkill()])
    assert registry.tools() == registry.tools()


@pytest.mark.parametrize(
    ("schema", "ok"),
    [
        (SCHEMA, True),
        ({"type": "array"}, False),
        ({"type": "object", "properties": {"a": {}}}, False),
        ({"type": "object", "properties": {"a": {"type": "string", "pattern": "x"}}}, False),
        ({"type": "object", "properties": {}, "required": ["a"]}, False),
    ],
)
def test_schema_validation(schema: dict[str, Any], ok: bool) -> None:
    assert (schema_errors(schema) == []) is ok


@pytest.mark.parametrize(
    ("args", "error"),
    [
        ({"minutes": 10}, None),
        ({"minutes": 10, "unit": "s", "label": "pasta"}, None),
        ({}, "manca l'argomento obbligatorio 'minutes'"),
        ({"minutes": "dieci"}, "'minutes' deve essere di tipo integer"),
        ({"minutes": True}, "'minutes' deve essere di tipo integer"),
        ({"minutes": 0}, "'minutes' deve essere ≥ 1"),
        ({"minutes": 5, "unit": "h"}, "'unit' deve essere uno tra"),
        ({"minutes": 5, "colore": "rosso"}, "argomento sconosciuto 'colore'"),
    ],
)
def test_args_validation(args: dict[str, Any], error: str | None) -> None:
    errors = args_errors(SCHEMA, args)
    if error is None:
        assert errors == []
    else:
        assert any(e.startswith(error) for e in errors), errors
