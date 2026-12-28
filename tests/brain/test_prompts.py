"""Prompt versionati e persona (T-104)."""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from jarvis.brain.prompts import describe_capabilities, load_prompt
from jarvis.core.contracts import PermissionLevel, ToolSpec
from jarvis.core.errors import ConfigError

VARS = {
    "assistant_name": "Jarvis",
    "user_title": "Signore",
    "humor_level": 1,
    "capabilities": "nessuna",
    "web_limits": "",
}


def test_persona_renders_with_version_and_hash() -> None:
    p = load_prompt("persona", **VARS)
    assert (
        p.version == 6
    )  # v2 cifre (ADR-007), v3 strumenti, v4 capacità dichiarate (ADR-010), v5 dati mancanti
    assert len(p.template_sha) == 12
    assert "Signore" in p.text
    assert "$" not in p.text


def _spec(description: str) -> ToolSpec:
    return ToolSpec(name="tool", description=description, parameters={}, level=PermissionLevel.L0)


def test_capabilities_come_from_the_enabled_tools() -> None:
    tools = [_spec("Elenca i timer attivi."), _spec("Promemoria o sveglia: ricordami (HH:MM).")]
    assert describe_capabilities(tools) == "elenca i timer attivi; promemoria o sveglia"
    assert "conversare" in describe_capabilities([])


def test_persona_within_800_tokens() -> None:
    p = load_prompt("persona", **VARS)
    assert len(p.text) / 3.3 <= 800


def test_render_is_byte_stable() -> None:
    a = load_prompt("persona", **VARS)
    b = load_prompt("persona", **VARS)
    assert a.text == b.text
    assert a.template_sha == b.template_sha


def test_missing_variable_is_clear_error() -> None:
    with pytest.raises(ConfigError, match=r"variabile mancante \$user_title"):
        load_prompt("persona", assistant_name="Jarvis", humor_level=1)


def test_missing_header_and_file(tmp_path: Path) -> None:
    (tmp_path / "x.md").write_text("ciao $nome")
    with pytest.raises(ConfigError, match="intestazione"):
        load_prompt("x", tmp_path, nome="a")
    with pytest.raises(ConfigError, match="non trovato"):
        load_prompt("assente", tmp_path)


def test_persona_eval_cases_are_well_formed() -> None:
    data = yaml.safe_load(Path("evals/m1/persona.yaml").read_text(encoding="utf-8"))
    cases = data["cases"]
    assert len(cases) == 10
    assert len({c["id"] for c in cases}) == 10
    assert all(c["input"] for c in cases)
