"""Skill d'esempio (L0): verifica che il percorso degli strumenti funzioni. Non attiva."""

from __future__ import annotations

from typing import Any

from jarvis.core.config import JarvisConfig
from jarvis.core.contracts import PermissionLevel, ToolContext, ToolResult, ToolSpec


class PingSkill:
    name = "ping"

    def tools(self) -> list[ToolSpec]:
        return [
            ToolSpec(
                name="ping",
                description="Verifica che gli strumenti di Jarvis rispondano. Restituisce 'pong'.",
                parameters={
                    "type": "object",
                    "properties": {"note": {"type": "string", "description": "testo da ripetere"}},
                },
                level=PermissionLevel.L0,
            )
        ]

    async def execute(self, tool: str, args: dict[str, Any], ctx: ToolContext) -> ToolResult:
        note = str(args.get("note", "")).strip()
        return ToolResult(ok=True, content=f"pong {note}".strip())


def create(cfg: JarvisConfig, deps: object) -> PingSkill:
    return PingSkill()
