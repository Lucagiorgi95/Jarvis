"""Pannello sistema (FR-HUD-004): CPU, RAM, disco e modello caricato, letti ogni 2 s."""

from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Any

import httpx
import psutil

GIB = 2**30


def read_machine(disk: Path) -> dict[str, Any]:
    """Bloccante (pochi ms): chiamarla in un thread."""
    mem, usage = psutil.virtual_memory(), psutil.disk_usage(str(disk))
    return {
        "cpu": psutil.cpu_percent(interval=None),
        "ram_used_gb": round((mem.total - mem.available) / GIB, 1),
        "ram_total_gb": round(mem.total / GIB, 1),
        "disk_free_gb": round(usage.free / GIB),
        "disk_total_gb": round(usage.total / GIB),
    }


class StatsReader:
    """`read()` non solleva mai: ciò che manca è None (NFR-REL-002)."""

    def __init__(
        self,
        llm_base_url: str,
        model: str,
        *,
        disk: Path,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self._model, self._disk = model, disk
        root = llm_base_url.rstrip("/").removesuffix("/v1")
        self._http = httpx.AsyncClient(base_url=root, timeout=1.0, transport=transport)

    async def read(self) -> dict[str, Any]:
        machine, model = await asyncio.gather(
            asyncio.to_thread(read_machine, self._disk), self._loaded_model()
        )
        return {"type": "stats", **machine, "model": model}

    async def _loaded_model(self) -> dict[str, Any]:
        """`/api/ps` di Ollama; un altro server LLM non ce l'ha: stato sconosciuto (None)."""
        out: dict[str, Any] = {"name": self._model, "loaded": None, "vram_gb": None, "others": []}
        try:
            response = await self._http.get("/api/ps")
            models = response.raise_for_status().json()["models"]
            names = {m["name"].removesuffix(":latest"): m for m in models}
            mine = names.pop(self._model.removesuffix(":latest"), None)
            out["loaded"] = mine is not None
            out["vram_gb"] = round(mine["size_vram"] / GIB, 1) if mine else None
            out["others"] = sorted(names)  # occupano la stessa VRAM: Jarvis rallenta
        except (httpx.HTTPError, KeyError, TypeError, ValueError):
            pass
        return out

    async def aclose(self) -> None:
        await self._http.aclose()
