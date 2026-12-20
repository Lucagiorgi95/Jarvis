"""Hub, vista e server: snapshot, eventi pubblici, comandi dal browser (T-601)."""

from __future__ import annotations

import asyncio
import json
from pathlib import Path
from typing import Any

import httpx
import pytest
import websockets

from evals.m3.lab import LabSkill
from jarvis.api.access import AccessPolicy
from jarvis.api.hub import Hub
from jarvis.api.server import ApiServer, create_api
from jarvis.api.stats import StatsReader
from jarvis.api.view import HudView, to_wire
from jarvis.core.bus import EventBus
from jarvis.core.config import SecuritySection
from jarvis.core.contracts import AudioClip, ToolCall
from jarvis.core.errors import ConfigError
from jarvis.core.events import SpeechEnded, ToolCallRequested, TranscriptReady
from jarvis.core.orchestrator import Orchestrator
from jarvis.security.gate import PolicyGate
from jarvis.skills.registry import SkillRegistry
from jarvis.skills.router import ToolRouter
from tests.fakes import FakeContextBuilder, FakeLLM

PORT = 18765


class Rig:
    """Orchestrator vero con LLM finto, server vero su una porta di test."""

    def __init__(self, script: list[Any], tmp_path: Path) -> None:
        self.lab, self.bus = LabSkill(), EventBus()
        router = ToolRouter(SkillRegistry([self.lab]), gate=PolicyGate(SecuritySection()))
        self.orch = Orchestrator(
            self.bus,
            FakeLLM(script),
            FakeContextBuilder(),
            tools=router.tools_for,
            execute_tool=router.execute,
            decision_prompt="decidi",
            confirm_timeout_s=3,
        )
        router.use_confirmer(self.orch.confirmations.request)
        self.view = HudView({"name": "Jarvis"}, confirm_timeout_s=3)
        self.hub = Hub(self.bus, self.view, self.orch.confirmations.resolve)
        (tmp_path / "index.html").write_text("<title>hud</title>")
        api = create_api(self.hub, AccessPolicy(), static_dir=tmp_path)
        self.server = ApiServer(api, host="127.0.0.1", port=PORT)

    async def __aenter__(self) -> Rig:
        self.orch.start()
        await self.server.start()
        return self

    async def __aexit__(self, *_: object) -> None:
        await self.server.aclose()
        await self.orch.stop()
        await self.bus.close()


async def until(ws: Any, event: str) -> list[dict[str, Any]]:
    """Messaggi ricevuti fino all'evento indicato, compreso."""
    seen: list[dict[str, Any]] = []
    while True:
        message = json.loads(await asyncio.wait_for(ws.recv(), 3))
        seen.append(message)
        if message.get("event") == event or message["type"] == event:
            return seen


def connect(**kw: Any) -> Any:
    return websockets.connect(f"ws://127.0.0.1:{PORT}/ws", **kw)


async def test_text_turn_streams_to_the_browser_and_survives_reload(tmp_path: Path) -> None:
    async with Rig(["Buongiorno a Lei, Signore."], tmp_path) as _:
        async with connect() as ws:
            assert (await until(ws, "snapshot"))[0]["state"] == "idle"
            await ws.send(json.dumps({"type": "text", "text": "  buongiorno "}))
            seen = await until(ws, "AssistantMessage")
            names = [m.get("event") for m in seen]
            assert names.index("UserTextInput") < names.index("AssistantTextDelta")
            assert (
                "text_ms" in next(m for m in seen if m["event"] == "AssistantTextDelta")["latency"]
            )
        async with connect() as ws:  # pagina ricaricata
            snapshot = (await until(ws, "snapshot"))[0]
            assert [(e["role"], e["text"]) for e in snapshot["entries"]] == [
                ("user", "buongiorno"),
                ("assistant", "Buongiorno a Lei, Signore."),
            ]


async def test_l2_confirmation_works_from_the_browser_only(tmp_path: Path) -> None:
    """FR-HUD-003: azione L2 approvata con un clic, senza voce."""
    spotify = ToolCall(call_id="c1", tool="open_app", args={"name": "Spotify"})
    async with Rig([spotify, "NO", "Aperto."], tmp_path) as rig, connect() as ws:
        await ws.send(json.dumps({"type": "text", "text": "Apri il programma Spotify"}))
        asked = (await until(ws, "ConfirmationRequired"))[-1]["data"]
        assert "Spotify" in asked["summary"] and asked["timeout_s"] == 3
        assert rig.view.snapshot()["confirmation"]["call_id"] == "c1"  # visibile anche dopo reload
        await ws.send(json.dumps({"type": "confirm", "call_id": "altro", "approved": True}))
        assert "scaduta" in (await until(ws, "rejected"))[-1]["reason"]
        assert rig.lab.executed == []  # vale solo per quella chiamata
        await ws.send(json.dumps({"type": "confirm", "call_id": "c1", "approved": True}))
        await until(ws, "AssistantMessage")
        assert rig.lab.executed == ["open_app"]
        snapshot = rig.view.snapshot()
        assert snapshot["confirmation"] is None
        assert snapshot["tools"][0]["result"]["ok"] is True
        assert not any("Procedo?" in e["text"] for e in snapshot["entries"])  # solo nel riquadro


async def test_foreign_page_cannot_connect(tmp_path: Path) -> None:
    async with Rig([], tmp_path):
        with pytest.raises(websockets.exceptions.InvalidStatus):
            async with connect(origin="https://sito-ostile.example"):
                pass
        async with httpx.AsyncClient(base_url=f"http://127.0.0.1:{PORT}") as http:
            page = await http.get("/")
            assert page.status_code == 200
            assert "default-src 'self'" in page.headers["content-security-policy"]
            assert (await http.get("/", headers={"host": "ostile.example"})).status_code == 403


async def test_bad_commands_are_refused_and_connection_survives(tmp_path: Path) -> None:
    async with Rig(["ok"], tmp_path), connect() as ws:
        await until(ws, "snapshot")
        for bad in ({"type": "esegui"}, {"type": "text", "text": ""}, {"type": "text"}, [1]):
            await ws.send(json.dumps(bad))
            assert (await until(ws, "rejected"))[-1]["reason"] == "comando non valido"
        await ws.send(json.dumps({"type": "privacy", "on": True}))
        await until(ws, "PrivacyChanged")
        await ws.send(json.dumps({"type": "listen"}))
        assert "privata" in (await until(ws, "rejected"))[-1]["reason"]


async def test_busy_port_and_open_lan_are_clear_errors(tmp_path: Path) -> None:
    async with Rig([], tmp_path) as rig:
        second = ApiServer(create_api(rig.hub, AccessPolicy(), static_dir=tmp_path),
                           host="127.0.0.1", port=PORT)  # fmt: skip
        with pytest.raises(ConfigError, match="occupata"):
            await second.start()
    with pytest.raises(ConfigError, match="TOKEN"):
        ApiServer(create_api(rig.hub, AccessPolicy(), static_dir=tmp_path), host="0.0.0.0", port=1)


def test_audio_and_secrets_never_reach_the_browser() -> None:
    view = HudView({}, confirm_timeout_s=20)
    assert view.apply(SpeechEnded(clip=AudioClip(pcm=b"\x01\x02"))) is None
    wire = to_wire(ToolCallRequested(call_id="c", tool="x", args={"password": "abc", "a": 1}))
    assert wire["data"]["args"] == {"password": "***", "a": 1}
    assert view.apply(TranscriptReady(text="  ")) is not None
    assert view.snapshot()["entries"] == []


async def test_stats_report_other_models_and_tolerate_a_missing_server() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        mine = {"name": "jarvis:latest", "size_vram": 6 * 2**30}
        return httpx.Response(200, json={"models": [mine, {"name": "altro:9b", "size_vram": 1}]})

    reader = StatsReader("http://x/v1", "jarvis", disk=Path.cwd(),
                         transport=httpx.MockTransport(handler))  # fmt: skip
    stats = await reader.read()
    assert stats["model"] == {
        "name": "jarvis", "loaded": True, "vram_gb": 6.0, "others": ["altro:9b"],
    }  # fmt: skip
    assert stats["ram_total_gb"] > 0
    await reader.aclose()
    down = httpx.MockTransport(lambda _: httpx.Response(404))
    reader = StatsReader("http://x/v1", "jarvis", disk=Path.cwd(), transport=down)
    assert (await reader.read())["model"]["loaded"] is None
    await reader.aclose()
