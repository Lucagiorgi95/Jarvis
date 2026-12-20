"""Skill `timer` (L1): avvia, elenca e annulla timer; alla scadenza avvisa a voce (UAT-2).

I timer vivono in memoria (asyncio): un riavvio li perde finché non c'è lo storage (M4).
"""

from __future__ import annotations

import asyncio
import itertools
import time
from dataclasses import dataclass
from datetime import timedelta
from typing import Any

import structlog

from jarvis.core.config import JarvisConfig
from jarvis.core.contracts import PermissionLevel, ToolContext, ToolResult, ToolSpec
from jarvis.core.events import SpeakRequest
from jarvis.core.grounding import MISSING, SOURCE_KEY
from jarvis.skills.registry import SkillDeps

log = structlog.get_logger(__name__)
MAX_TIMERS = 10
MAX_SECONDS = 24 * 3600
_NO_ARGS: dict[str, Any] = {"type": "object", "properties": {}}
_SAID = {SOURCE_KEY: "number"}  # mai una durata scelta dal modello
_LABEL = {"type": "string", "description": "nome facoltativo, es. pasta"}


def spoken_duration(seconds: float) -> str:
    """90 → "1 minuto e 30 secondi" (cifre: il normalizzatore TTS le dice a voce)."""
    total = round(seconds)
    h, rest = divmod(total, 3600)
    m, s = divmod(rest, 60)
    parts = [
        f"{n} {one if n == 1 else many}"
        for n, one, many in ((h, "ora", "ore"), (m, "minuto", "minuti"), (s, "secondo", "secondi"))
        if n
    ]
    return " e ".join(parts) if parts else "0 secondi"


@dataclass
class _Timer:
    label: str
    seconds: float
    due: float  # time.monotonic()
    task: asyncio.Task[None]


class TimerSkill:
    name = "timer"

    def __init__(self, deps: SkillDeps, user_title: str) -> None:
        self._deps = deps
        self._title = user_title
        self._timers: dict[int, _Timer] = {}
        self._ids = itertools.count(1)

    def tools(self) -> list[ToolSpec]:
        start = {
            "type": "object",
            "properties": {
                "minutes": {"type": "number", "minimum": 0, "description": "durata", **_SAID},
                "seconds": {"type": "integer", "minimum": 0, "description": "durata", **_SAID},
                "label": _LABEL,
            },
        }
        cancel = {"type": "object", "properties": {"label": _LABEL}}
        L1, L0 = PermissionLevel.L1, PermissionLevel.L0
        return [
            ToolSpec(
                name="start_timer",
                description=(
                    "Avvia un timer o conto alla rovescia di N minuti o secondi, con un nome "
                    "facoltativo (es. pasta); avvisa a voce alla scadenza."
                ),
                parameters=start,
                level=L1,
                idempotent=False,
            ),
            ToolSpec(
                name="list_timers",
                description="Elenca i timer attivi e quanto manca alla scadenza.",
                parameters=_NO_ARGS,
                level=L0,
            ),
            ToolSpec(
                name="cancel_timer",
                description="Annulla o ferma un timer attivo (per nome, altrimenti l'ultimo).",
                parameters=cancel,
                level=L1,
            ),
        ]

    async def execute(self, tool: str, args: dict[str, Any], ctx: ToolContext) -> ToolResult:
        if tool == "start_timer":
            return self._start(args)
        if tool == "list_timers":
            return self._list()
        return self._cancel(str(args.get("label", "")).strip().lower())

    def _start(self, args: dict[str, Any]) -> ToolResult:
        seconds = float(args.get("minutes", 0)) * 60 + int(args.get("seconds", 0))
        if not 0 < seconds <= MAX_SECONDS:
            error = "manca una durata valida (da 1 secondo a 24 ore): chiedila all'utente"
            return ToolResult(ok=False, content="", error=error, data=MISSING)
        if len(self._timers) >= MAX_TIMERS:
            return _fail(f"ci sono già {MAX_TIMERS} timer attivi")
        label = str(args.get("label", "")).strip().lower()
        timer_id = next(self._ids)
        task = asyncio.create_task(self._ring(timer_id, seconds), name=f"timer:{timer_id}")
        self._timers[timer_id] = _Timer(label, seconds, time.monotonic() + seconds, task)
        at = self._deps.now() + timedelta(seconds=seconds)
        what = f"timer {label} " if label else "timer "
        return ToolResult(
            ok=True,
            content=f"{what}di {spoken_duration(seconds)} avviato: suona alle {at:%H:%M}",
            data={"id": timer_id, "due": at.isoformat(timespec="seconds")},
        )

    def _list(self) -> ToolResult:
        if not self._timers:
            return ToolResult(ok=True, content="nessun timer attivo")
        now = time.monotonic()
        items = [
            f"{t.label or 'senza nome'}: mancano {spoken_duration(max(0.0, t.due - now))}"
            for t in self._timers.values()
        ]
        return ToolResult(ok=True, content="; ".join(items))

    def _cancel(self, label: str) -> ToolResult:
        matches = [i for i, t in self._timers.items() if not label or t.label == label]
        if not matches:
            return _fail(f"nessun timer attivo{f' con nome {label}' if label else ''}")
        timer = self._timers.pop(matches[-1])
        timer.task.cancel()
        return ToolResult(ok=True, content=f"timer {timer.label or 'senza nome'} annullato")

    async def _ring(self, timer_id: int, seconds: float) -> None:
        await asyncio.sleep(seconds)
        timer = self._timers.pop(timer_id, None)
        if timer is None:
            return
        what = f"il timer {timer.label}" if timer.label else "il timer"
        text = f"{self._title}, {what} di {spoken_duration(timer.seconds)} è scaduto."
        log.info("timer_rang", label=timer.label, seconds=timer.seconds)
        if self._deps.bus is not None:
            self._deps.bus.publish(SpeakRequest(text=text))

    async def aclose(self) -> None:
        tasks = [t.task for t in self._timers.values()]
        self._timers.clear()
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)


def _fail(error: str) -> ToolResult:
    return ToolResult(ok=False, content="", error=error)


def create(cfg: JarvisConfig, deps: SkillDeps) -> TimerSkill:
    return TimerSkill(deps, cfg.app.user_title)
