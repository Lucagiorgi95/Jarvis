"""Skill `system_info` (L0): CPU, memoria, disco e batteria del computer (psutil, BSD-3)."""

from __future__ import annotations

import asyncio
from collections.abc import Callable
from pathlib import Path
from typing import Any

import psutil

from jarvis.core.config import JarvisConfig
from jarvis.core.contracts import PermissionLevel, ToolContext, ToolResult, ToolSpec
from jarvis.skills.registry import SkillDeps

GB = 1024**3
Probe = Callable[[], dict[str, Any]]


def read_system() -> dict[str, Any]:
    """Lettura sincrona (cpu_percent attende 0,3 s): chiamata in un thread."""
    mem = psutil.virtual_memory()
    disk = psutil.disk_usage(Path.home().anchor or "/")
    battery = psutil.sensors_battery()
    return {
        "cpu_percent": psutil.cpu_percent(interval=0.3),
        "ram_used_gb": (mem.total - mem.available) / GB,
        "ram_total_gb": mem.total / GB,
        "disk_free_gb": disk.free / GB,
        "disk_total_gb": disk.total / GB,
        "battery_percent": None if battery is None else battery.percent,
        "plugged": None if battery is None else battery.power_plugged,
    }


def describe(info: dict[str, Any]) -> str:
    parts = [
        f"CPU al {info['cpu_percent']:.0f}%",
        f"RAM {info['ram_used_gb']:.1f} GB usati su {info['ram_total_gb']:.0f}",
        f"disco {info['disk_free_gb']:.0f} GB liberi su {info['disk_total_gb']:.0f}",
    ]
    if info["battery_percent"] is None:
        parts.append("nessuna batteria (computer fisso)")
    else:
        state = "in carica" if info["plugged"] else "a batteria"
        parts.append(f"batteria al {info['battery_percent']:.0f}%, {state}")
    return "; ".join(parts).replace(".", ",")


class SystemInfoSkill:
    name = "system_info"

    def __init__(self, probe: Probe = read_system) -> None:
        self._probe = probe

    def tools(self) -> list[ToolSpec]:
        return [
            ToolSpec(
                name="get_system_info",
                description=(
                    "Stato del computer: uso della CPU (processore), memoria RAM, spazio "
                    "su disco, livello della batteria (quanta batteria, "
                    "quanta memoria, quanto spazio)."
                ),
                parameters={"type": "object", "properties": {}},
                level=PermissionLevel.L0,
            )
        ]

    async def execute(self, tool: str, args: dict[str, Any], ctx: ToolContext) -> ToolResult:
        info = await asyncio.to_thread(self._probe)
        return ToolResult(ok=True, content=describe(info), data=info)


def create(cfg: JarvisConfig, deps: SkillDeps) -> SystemInfoSkill:
    return SystemInfoSkill()
