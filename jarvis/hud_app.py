"""`jarvis hud`: assistente + API + interfaccia nel browser, in un solo processo.

Il server parte subito e mostra l'avanzamento: caricare modello e voce richiede ~40 s.
"""

from __future__ import annotations

import asyncio
import contextlib
import sys
import webbrowser
from pathlib import Path
from typing import TYPE_CHECKING, Any

import structlog

from jarvis.api.access import AccessPolicy
from jarvis.api.hub import Hub
from jarvis.api.server import ApiServer, create_api
from jarvis.api.stats import StatsReader
from jarvis.api.view import HudView
from jarvis.app import JarvisApp, build_app
from jarvis.core.config import JarvisConfig
from jarvis.core.errors import ConfigError
from jarvis.core.events import ErrorOccurred

if TYPE_CHECKING:
    from jarvis.voice.runtime import VoiceRuntime

log = structlog.get_logger(__name__)
HUD_DIST = Path(__file__).resolve().parents[1] / "hud" / "dist"


def hud_meta(cfg: JarvisConfig, app: JarvisApp, *, voice: bool) -> dict[str, Any]:
    tools = app.skills.tools() if app.skills is not None else []
    return {
        "name": cfg.app.name,
        "user_title": cfg.app.user_title,
        "voice": voice,
        "tools": [
            {"name": t.name, "description": t.description, "level": int(t.level)} for t in tools
        ],
    }


class HudSession:
    """Assistente e server: `start()` apre la porta, `load()` scalda modello e voce."""

    def __init__(
        self, cfg: JarvisConfig, *, voice: bool, fake_llm: bool = False, static_dir: Path = HUD_DIST
    ) -> None:
        self._cfg, self._voice_on, self._fake = cfg, voice, fake_llm
        self.app = build_app(cfg, fake_llm=fake_llm, voice=voice)
        self.view = HudView(
            hud_meta(cfg, self.app, voice=voice), confirm_timeout_s=cfg.security.confirm_timeout_s
        )
        self.view.loading = "Mi sto avviando…"
        desk = self.app.orchestrator.confirmations
        self.hub = Hub(self.app.bus, self.view, desk.resolve)
        token = cfg.api.token.get_secret_value() if cfg.api.token is not None else None
        stats = StatsReader(cfg.llm.base_url, cfg.llm.model, disk=cfg.app.data_dir.resolve().parent)
        self.server = ApiServer(
            create_api(
                self.hub,
                AccessPolicy(token=token, dev_origins=tuple(cfg.api.dev_origins)),
                static_dir=static_dir,
                stats=stats,
            ),
            host=cfg.api.host,
            port=cfg.api.port,
            token=token,
        )
        self._voice: VoiceRuntime | None = None

    async def start(self) -> None:
        await self.server.start()

    async def load(self) -> None:
        """Modello in memoria e, se richiesta, voce. Senza voce Jarvis resta usabile scrivendo."""
        self.hub.set_loading(
            "Carico il modello…" if not self._voice_on else "Carico modello e voce…"
        )
        if self._voice_on:
            try:
                from jarvis.live import start_voice  # noqa: PLC0415  (extra voice)

                _, self._voice = await start_voice(
                    self._cfg, fake_llm=self._fake, app=self.app, write=lambda _: None
                )
            except Exception as exc:  # microfono assente, modelli mancanti, extra non installato
                log.exception("voice_unavailable")
                self.app.orchestrator.disable_voice()
                message = f"Voce non disponibile ({exc}). Si può continuare scrivendo."
                self.app.bus.publish(ErrorOccurred(module="voice", message=message))
                self.view.meta["voice"] = False
        if self._voice is None:
            await self.app.context.warm_up()
        self.hub.set_loading(None)

    async def aclose(self) -> None:
        if self._voice is not None:
            with contextlib.suppress(Exception):
                await self._voice.aclose()
        await self.server.aclose()
        await self.app.aclose()


def _print(text: str) -> None:
    sys.stdout.write(f"{text}\n")
    sys.stdout.flush()


async def _serve(cfg: JarvisConfig, *, voice: bool, fake_llm: bool, open_browser: bool) -> None:
    session = HudSession(cfg, voice=voice, fake_llm=fake_llm)
    try:
        await session.start()
        _print(f"Interfaccia: {session.server.url}  (Ctrl+C per uscire)")
        if open_browser:
            await asyncio.to_thread(webbrowser.open, session.server.url)
        await session.load()
        _print("Pronto." + (' Dica "Hey Jarvis".' if voice else ""))
        await asyncio.Event().wait()
    finally:
        await session.aclose()


def run_hud(
    cfg: JarvisConfig, *, voice: bool, fake_llm: bool = False, open_browser: bool = True
) -> int:
    try:
        asyncio.run(_serve(cfg, voice=voice, fake_llm=fake_llm, open_browser=open_browser))
    except KeyboardInterrupt:
        _print("\nA presto.")
    except ConfigError as exc:
        _print(f"❌ {exc}")
        return 1
    return 0
