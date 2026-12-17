"""Skill `clock` (L0): data, ora e giorno della settimana (FR-TOOL-005)."""

from __future__ import annotations

from typing import Any

from jarvis.core.config import JarvisConfig
from jarvis.core.contracts import PermissionLevel, ToolContext, ToolResult, ToolSpec
from jarvis.skills.registry import SkillDeps

DAYS = ("lunedì", "martedì", "mercoledì", "giovedì", "venerdì", "sabato", "domenica")
MONTHS = (
    "gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno",
    "luglio", "agosto", "settembre", "ottobre", "novembre", "dicembre",
)  # fmt: skip


class ClockSkill:
    name = "clock"

    def __init__(self, deps: SkillDeps) -> None:
        self._now = deps.now

    def tools(self) -> list[ToolSpec]:
        return [
            ToolSpec(
                name="get_datetime",
                description=(
                    "Data e ora attuali: che ora è, che ore sono, che giorno è oggi, "
                    "data di oggi, giorno della settimana, anno."
                ),
                parameters={"type": "object", "properties": {}},
                level=PermissionLevel.L0,
            )
        ]

    async def execute(self, tool: str, args: dict[str, Any], ctx: ToolContext) -> ToolResult:
        now = self._now()
        text = (
            f"{DAYS[now.weekday()]} {now.day} {MONTHS[now.month - 1]} {now.year}, ore {now:%H:%M}"
        )
        return ToolResult(ok=True, content=text, data={"iso": now.isoformat(timespec="minutes")})


def create(cfg: JarvisConfig, deps: SkillDeps) -> ClockSkill:
    return ClockSkill(deps)
