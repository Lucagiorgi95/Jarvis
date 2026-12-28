"""Skill `web` (L1, opt-in): ricerca su internet tramite un'istanza SearXNG (T-503).

L1 anche se è una lettura: la domanda esce dal computer. Così ogni ricerca va in audit e, in un
turno che ha già letto contenuti esterni, il Gate chiede conferma: un testo ostile non può
usare una ricerca per portare fuori dati.
"""

from __future__ import annotations

import asyncio
import subprocess
from typing import Any
from urllib.parse import urlsplit

import httpx

from jarvis.core.config import JarvisConfig
from jarvis.core.contracts import PermissionLevel, ToolContext, ToolResult, ToolSpec
from jarvis.core.errors import ConfigError
from jarvis.skills import searxng
from jarvis.skills.registry import SkillDeps

MAX_RESULTS = 5
MAX_SNIPPET = 400


class WebSkill:
    name = "web"

    def __init__(
        self,
        url: str,
        transport: httpx.AsyncBaseTransport | None = None,
        server: subprocess.Popen[bytes] | None = None,
    ) -> None:
        # i tentativi coprono i ~3 s di avvio di SearXNG
        transport = transport or httpx.AsyncHTTPTransport(retries=2)
        self._client = httpx.AsyncClient(base_url=url, timeout=8.0, transport=transport)
        self._server = server

    def tools(self) -> list[ToolSpec]:
        return [
            ToolSpec(
                name="web_search",
                description=(
                    "Cerca su internet informazioni aggiornate: notizie, prezzi, meteo, che tempo "
                    "fa, previsioni, se piove o pioverà, "
                    "quanto costa, quanto vale adesso, bitcoin, borsa, quotazioni, orari di "
                    "apertura, risultati sportivi, chi ha vinto, eventi recenti, siti online, "
                    "web, Google. "
                    "Non serve per cultura generale, calcoli o fatti che non cambiano."
                ),
                parameters={
                    "type": "object",
                    "properties": {
                        "query": {
                            "type": "string",
                            "description": "Parole da cercare, senza dati personali dell'utente",
                        }
                    },
                    "required": ["query"],
                },
                level=PermissionLevel.L1,
            )
        ]

    async def execute(self, tool: str, args: dict[str, Any], ctx: ToolContext) -> ToolResult:
        query = str(args["query"]).strip()
        if not query:
            return _failed("manca il testo da cercare")
        params = {"q": query, "format": "json", "language": "it", "safesearch": "1"}
        try:
            response = await self._client.get("/search", params=params)
            response.raise_for_status()
            results = response.json()["results"][:MAX_RESULTS]
            content = "\n".join(_line(r) for r in results)
        except httpx.HTTPStatusError as exc:
            hint = " (il formato json è attivo?)" if exc.response.status_code == 403 else ""
            return _failed(f"il motore di ricerca risponde {exc.response.status_code}{hint}")
        except httpx.HTTPError:
            return _failed("il motore di ricerca non è raggiungibile")
        except (ValueError, KeyError, TypeError, AttributeError):
            return _failed("il motore di ricerca ha dato una risposta illeggibile")
        if not results:
            return _failed("nessun risultato trovato")
        return ToolResult(ok=True, content=content, untrusted=True)

    async def aclose(self) -> None:
        await self._client.aclose()
        if self._server is not None:  # communicate chiude stdin: SearXNG esce
            await asyncio.to_thread(self._server.communicate)


def _line(result: dict[str, Any]) -> str:
    site = (urlsplit(result["url"]).hostname or "").removeprefix("www.")
    date = str(result.get("publishedDate") or "")[:10]
    head = f"[{site}{', ' + date if date else ''}] {result.get('title') or ''}"
    return f"{head}: {(result.get('content') or '')[:MAX_SNIPPET]}"


def _failed(error: str) -> ToolResult:
    return ToolResult(ok=False, content="", error=error)


def create(cfg: JarvisConfig, deps: SkillDeps) -> WebSkill:
    web = cfg.integrations.web
    if not web.enabled:  # il consenso alla rete è uno solo: `integrations.web.enabled`
        raise ConfigError(
            "si attiva con integrations.web.enabled, non da skills.enabled", key="skills.enabled"
        )
    server = searxng.start(cfg.app.models_dir / "searxng", web.url)
    return WebSkill(web.url, server=server)
