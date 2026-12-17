"""Audit log append-only delle azioni L1+ (FR-SEC-003, T-303).

SQLite locale (`security.audit_db_path`): chi (turno), cosa (strumento, argomenti), quando,
livello effettivo, verdetto ed esito. Trigger SQL bloccano UPDATE e DELETE; le skill non
ricevono mai questo oggetto. Si alimenta dal bus (`ToolCallCompleted`) e dalle decisioni del
Gate: nessun modulo deve ricordarsi di scrivere qui.
"""

from __future__ import annotations

import asyncio
import json
import re
import sqlite3
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import structlog

from jarvis.core.bus import EventBus
from jarvis.core.contracts import PermissionLevel
from jarvis.core.events import ToolCallCompleted
from jarvis.security.gate import PolicyGate

log = structlog.get_logger(__name__)
_SECRET_KEY = re.compile(r"(?i)pin|password|token|secret|key")
_SCHEMA = """
CREATE TABLE IF NOT EXISTS audit (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts TEXT NOT NULL, turn_id TEXT, call_id TEXT NOT NULL, tool TEXT NOT NULL,
    args TEXT NOT NULL, level INTEGER NOT NULL, verdict TEXT NOT NULL,
    ok INTEGER NOT NULL, error TEXT
);
CREATE TRIGGER IF NOT EXISTS audit_no_update BEFORE UPDATE ON audit
BEGIN SELECT RAISE(ABORT, 'audit append-only'); END;
CREATE TRIGGER IF NOT EXISTS audit_no_delete BEFORE DELETE ON audit
BEGIN SELECT RAISE(ABORT, 'audit append-only'); END;
"""


class AuditLog:
    def __init__(self, path: Path) -> None:
        self._path = path
        self._ready = False

    def attach(self, bus: EventBus, gate: PolicyGate) -> None:
        async def on_completed(event: ToolCallCompleted) -> None:
            found = gate.pop_decision(event.call_id)
            if found is None or found[1].level < PermissionLevel.L1:
                return  # mai passata dal Gate (strumento inesistente…) o sola lettura
            call, decision = found
            row = (
                datetime.now(UTC).isoformat(timespec="seconds"),
                str(event.turn_id) if event.turn_id else None,
                call.call_id,
                call.tool,
                json.dumps(_redact(call.args), ensure_ascii=False),
                int(decision.level),
                decision.verdict,
                int(event.result.ok),
                event.result.error,
            )
            await asyncio.to_thread(self._insert, row)

        bus.subscribe(ToolCallCompleted, on_completed, name="security.audit")

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self._path)
        if not self._ready:  # creato al primo uso: nessun file se non si agisce mai
            conn.executescript(_SCHEMA)
            self._ready = True
        return conn

    def _insert(self, row: tuple[Any, ...]) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO audit (ts, turn_id, call_id, tool, args, level, verdict, ok, error)"
                " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                row,
            )
        conn.close()
        log.info("audit_recorded", tool=row[3], level=row[5], verdict=row[6], ok=bool(row[7]))

    def records(self) -> list[dict[str, Any]]:
        """Righe in ordine di inserimento (per test, CLI e HUD)."""
        if not self._path.exists():
            return []
        with self._connect() as conn:
            conn.row_factory = sqlite3.Row
            rows = [dict(r) for r in conn.execute("SELECT * FROM audit ORDER BY id")]
        conn.close()
        return rows


def _redact(args: dict[str, Any]) -> dict[str, Any]:
    return {k: "***" if _SECRET_KEY.search(k) else v for k, v in args.items()}
