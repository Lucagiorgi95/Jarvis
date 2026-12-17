"""Permission Gate e audit (T-303, FR-SEC-001/003)."""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any
from uuid import uuid4

import pytest
from pydantic import SecretStr

from jarvis.core.bus import EventBus
from jarvis.core.config import SecuritySection
from jarvis.core.contracts import PermissionLevel as L
from jarvis.core.contracts import ToolCall, ToolContext, ToolResult, ToolSpec
from jarvis.core.events import ToolCallCompleted
from jarvis.security.audit import AuditLog
from jarvis.security.gate import PolicyGate

PARAMS: dict[str, Any] = {"type": "object", "properties": {}}


def spec(level: L) -> ToolSpec:
    return ToolSpec(name="act", description="azione", parameters=PARAMS, level=level)


def call(n: int = 1, **args: Any) -> ToolCall:
    return ToolCall(call_id=f"c{n}", tool="act", args=args)


def ctx(untrusted: bool = False) -> ToolContext:
    return ToolContext(turn_id=uuid4(), untrusted_in_turn=untrusted)


@pytest.mark.parametrize(
    ("level", "untrusted", "verdict", "effective"),
    [
        (L.L0, False, "allow", L.L0),
        (L.L0, True, "allow", L.L0),
        (L.L1, False, "allow", L.L1),
        (L.L1, True, "confirm", L.L2),  # contenuti non fidati: L1 → L2
        (L.L2, False, "confirm", L.L2),
        (L.L3, False, "deny", L.L3),  # L3 disattivato di default
    ],
)
async def test_levels(level: L, untrusted: bool, verdict: str, effective: L) -> None:
    decision = await PolicyGate(SecuritySection()).check(call(), spec(level), ctx(untrusted))
    assert (decision.verdict, decision.level) == (verdict, effective)


async def test_l3_needs_flag_and_pin() -> None:
    only_flag = PolicyGate(SecuritySection(l3_enabled=True))
    assert (await only_flag.check(call(), spec(L.L3), ctx())).verdict == "deny"
    gate = PolicyGate(SecuritySection(l3_enabled=True, pin=SecretStr("4712")))
    assert (await gate.check(call(), spec(L.L3), ctx())).verdict == "confirm"
    assert gate.verify_pin("sì, 4 7 1 2") and not gate.verify_pin("sì 4713")
    assert not gate.verify_pin("sì")


async def record(tmp_path: Path, level: L, ok: bool = True, **args: Any) -> AuditLog:
    bus, gate, audit = EventBus(), PolicyGate(SecuritySection()), AuditLog(tmp_path / "a.sqlite")
    audit.attach(bus, gate)
    await gate.check(call(**args), spec(level), ctx())
    result = ToolResult(ok=ok, content="", error=None if ok else "no")
    bus.publish(ToolCallCompleted(call_id="c1", result=result))
    await bus.close()
    return audit


async def test_audit_records_l1_plus_only(tmp_path: Path) -> None:
    assert (await record(tmp_path, L.L0)).records() == []
    rows = (await record(tmp_path, L.L1, minutes=5, pin="1234")).records()
    assert len(rows) == 1
    row = rows[0]
    assert (row["tool"], row["level"], row["verdict"], row["ok"]) == ("act", 1, "allow", 1)
    assert '"minutes": 5' in row["args"] and "1234" not in row["args"]  # segreti oscurati


async def test_audit_is_append_only(tmp_path: Path) -> None:
    await record(tmp_path, L.L2, ok=False)
    conn = sqlite3.connect(tmp_path / "a.sqlite")
    for sql in ("UPDATE audit SET ok = 1", "DELETE FROM audit"):
        with pytest.raises(sqlite3.DatabaseError, match="append-only"):
            conn.execute(sql)
    conn.close()


async def test_no_audit_file_until_first_action(tmp_path: Path) -> None:
    audit = AuditLog(tmp_path / "a.sqlite")
    audit.attach(EventBus(), PolicyGate(SecuritySection()))
    assert not (tmp_path / "a.sqlite").exists() and audit.records() == []
