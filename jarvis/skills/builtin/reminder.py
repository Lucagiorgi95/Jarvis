"""Skill `reminder` (L1): promemoria e sveglie a un orario o tra N minuti; avviso a voce.

In memoria (asyncio) fino allo storage di M4: un riavvio li perde.
"""

from __future__ import annotations

import asyncio
import itertools
import re
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any

import structlog

from jarvis.core.config import JarvisConfig
from jarvis.core.contracts import PermissionLevel, ToolContext, ToolResult, ToolSpec
from jarvis.core.events import SpeakRequest
from jarvis.core.grounding import MISSING, SOURCE_KEY
from jarvis.skills.registry import SkillDeps

log = structlog.get_logger(__name__)
MAX_REMINDERS = 20
_AT = re.compile(r"^\s*([01]?\d|2[0-3])(?:[:.]([0-5]\d))?\s*$")
_TEXT = {"type": "string", "description": "cosa ricordare (vuoto per una sveglia)"}


def due_time(now: datetime, at: str | None, in_minutes: float | None) -> datetime:
    """Prossima scadenza: "HH:MM" oggi (o domani se già passata), oppure tra N minuti."""
    if in_minutes is not None:
        if not 0 < in_minutes <= 7 * 24 * 60:
            raise ValueError("i minuti devono essere tra 1 e una settimana")
        return now + timedelta(minutes=in_minutes)
    match = _AT.match(at or "")
    if match is None:
        raise ValueError("manca l'orario: chiedi all'utente quando, non sceglierlo tu")
    due = now.replace(hour=int(match[1]), minute=int(match[2] or 0), second=0, microsecond=0)
    return due if due > now else due + timedelta(days=1)


@dataclass
class _Reminder:
    text: str
    due: datetime
    task: asyncio.Task[None]


class ReminderSkill:
    name = "reminder"

    def __init__(self, deps: SkillDeps, user_title: str) -> None:
        self._deps = deps
        self._title = user_title
        self._items: dict[int, _Reminder] = {}
        self._ids = itertools.count(1)

    def tools(self) -> list[ToolSpec]:
        add = {
            "type": "object",
            "properties": {
                "text": _TEXT,
                "at": {
                    "type": "string",
                    "description": "orario HH:MM (oggi o domani)",
                    SOURCE_KEY: "number",
                },
                "in_minutes": {
                    "type": "number",
                    "minimum": 0,
                    "description": "tra quanti minuti",
                    SOURCE_KEY: "number",
                },
            },
        }
        cancel = {"type": "object", "properties": {"text": _TEXT}}
        return [
            ToolSpec(
                name="add_reminder",
                description=(
                    "Promemoria o sveglia: ricordami di fare qualcosa, svegliami, avvisami a "
                    "un'ora precisa (HH:MM) o tra N minuti; avvisa a voce."
                ),
                parameters=add,
                level=PermissionLevel.L1,
                idempotent=False,
            ),
            ToolSpec(
                name="list_reminders",
                description="Elenca promemoria e sveglie in programma.",
                parameters={"type": "object", "properties": {}},
                level=PermissionLevel.L0,
            ),
            ToolSpec(
                name="cancel_reminder",
                description="Annulla un promemoria o una sveglia (per testo, altrimenti l'ultimo).",
                parameters=cancel,
                level=PermissionLevel.L1,
            ),
        ]

    async def execute(self, tool: str, args: dict[str, Any], ctx: ToolContext) -> ToolResult:
        if tool == "add_reminder":
            return self._add(args)
        if tool == "list_reminders":
            return self._list()
        return self._cancel(str(args.get("text", "")).strip().lower())

    def _add(self, args: dict[str, Any]) -> ToolResult:
        now = self._deps.now()
        minutes = args.get("in_minutes")
        try:
            due = due_time(now, args.get("at"), float(minutes) if minutes is not None else None)
        except ValueError as exc:
            return ToolResult(ok=False, content="", error=str(exc), data=MISSING)
        if len(self._items) >= MAX_REMINDERS:
            return _fail(f"ci sono già {MAX_REMINDERS} promemoria")
        text = str(args.get("text", "")).strip()
        item_id = next(self._ids)
        delay = (due - now).total_seconds()
        task = asyncio.create_task(self._ring(item_id, delay), name=f"reminder:{item_id}")
        self._items[item_id] = _Reminder(text, due, task)
        day = "domani" if due.date() > now.date() else "oggi"
        what = f"promemoria «{text}» impostato" if text else "sveglia impostata"
        return ToolResult(
            ok=True,
            content=f"{what} per {day} alle {due:%H:%M}",
            data={"id": item_id, "due": due.isoformat(timespec="minutes")},
        )

    def _list(self) -> ToolResult:
        if not self._items:
            return ToolResult(ok=True, content="nessun promemoria in programma")
        items = sorted(self._items.values(), key=lambda r: r.due)
        return ToolResult(
            ok=True, content="; ".join(f"{r.due:%H:%M} {r.text or 'sveglia'}" for r in items)
        )

    def _cancel(self, text: str) -> ToolResult:
        matches = [i for i, r in self._items.items() if not text or text in r.text.lower()]
        if not matches:
            return _fail("nessun promemoria corrispondente")
        item = self._items.pop(matches[-1])
        item.task.cancel()
        return ToolResult(
            ok=True, content=f"annullato: {item.text or 'sveglia'} delle {item.due:%H:%M}"
        )

    async def _ring(self, item_id: int, delay: float) -> None:
        await asyncio.sleep(delay)
        item = self._items.pop(item_id, None)
        if item is None:
            return
        if item.text:
            message = f"{self._title}, le ricordo: {item.text}."
        else:
            message = f"{self._title}, sono le {item.due:%H:%M}: è l'ora che mi aveva chiesto."
        log.info("reminder_rang", has_text=bool(item.text))
        if self._deps.bus is not None:
            self._deps.bus.publish(SpeakRequest(text=message))

    async def aclose(self) -> None:
        tasks = [r.task for r in self._items.values()]
        self._items.clear()
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)


def _fail(error: str) -> ToolResult:
    return ToolResult(ok=False, content="", error=error)


def create(cfg: JarvisConfig, deps: SkillDeps) -> ReminderSkill:
    return ReminderSkill(deps, cfg.app.user_title)
