"""Ricerca web (T-503): opt-in, risultati non fidati, errori leggibili, conferma."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any
from uuid import uuid4

import httpx
import pytest

from jarvis.brain.prompts import describe_capabilities, web_limits
from jarvis.core.config import JarvisConfig, load
from jarvis.core.contracts import ToolCall, ToolContext, ToolResult
from jarvis.core.errors import ConfigError
from jarvis.security.gate import PolicyGate
from jarvis.skills.builtin.web import WebSkill
from jarvis.skills.registry import load_registry
from jarvis.skills.router import ToolRouter

CTX = ToolContext(turn_id=uuid4())
HIT = {
    "url": "https://www.example.org/oro",
    "title": "Prezzo dell'oro",
    "content": "x" * 900,
    "publishedDate": "2026-12-22T08:00:00",
}


async def search(reply: Callable[[httpx.Request], httpx.Response]) -> ToolResult:
    skill = WebSkill("http://searx.test", httpx.MockTransport(reply))
    try:
        return await skill.execute("web_search", {"query": "prezzo oro"}, CTX)
    finally:
        await skill.aclose()


def web_cfg(enabled: bool) -> JarvisConfig:
    cfg = load()
    # non locale: i test non avviano l'istanza SearXNG installata su questo PC
    update = {"enabled": enabled, "url": "http://searx.test"}
    web = cfg.integrations.web.model_copy(update=update)
    return cfg.model_copy(update={"integrations": cfg.integrations.model_copy(update={"web": web})})


async def test_results_are_untrusted_short_and_name_the_site() -> None:
    seen: list[httpx.Request] = []

    def reply(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, json={"results": [HIT] * 9})

    result = await search(reply)
    assert result.ok and result.untrusted
    lines = result.content.splitlines()
    assert len(lines) == 5 and len(lines[0]) < 500
    assert lines[0].startswith("[example.org, 2026-12-22] Prezzo dell'oro: xxx")
    assert dict(seen[0].url.params)["q"] == "prezzo oro"


def _offline(request: httpx.Request) -> httpx.Response:
    raise httpx.ConnectError("spento", request=request)


@pytest.mark.parametrize(
    ("reply", "error"),
    [
        (_offline, "non è raggiungibile"),
        (lambda _: httpx.Response(403), "formato json"),
        (lambda _: httpx.Response(200, text="<html>"), "illeggibile"),
        (lambda _: httpx.Response(200, json={"results": [{"title": "senza url"}]}), "illeggibile"),
        (lambda _: httpx.Response(200, json={"results": []}), "nessun risultato"),
    ],
)
async def test_failures_are_readable(reply: Any, error: str) -> None:
    result = await search(reply)
    assert not result.ok and error in (result.error or "")


def test_off_by_default_and_only_the_integration_turns_it_on() -> None:
    assert load().integrations.web.enabled is False
    off, on = load_registry(web_cfg(False)), load_registry(web_cfg(True))
    assert off.get("web_search") is None and on.get("web_search") is not None
    assert "internet" in web_limits(off.tools()) and "internet" not in web_limits(on.tools())
    assert "risultato di una ricerca" in describe_capabilities(on.tools())
    assert "risultato di una ricerca" not in describe_capabilities(off.tools())
    cfg = web_cfg(False)
    sneaky = cfg.model_copy(update={"skills": cfg.skills.model_copy(update={"enabled": ["web"]})})
    with pytest.raises(ConfigError, match=r"integrations\.web"):
        load_registry(sneaky)


async def test_second_search_after_reading_the_web_needs_confirmation() -> None:
    spec = load_registry(web_cfg(True)).get("web_search")
    assert spec is not None
    gate, call = PolicyGate(load().security), ToolCall(call_id="1", tool="web_search")
    assert (await gate.check(call, spec[1], CTX)).verdict == "allow"
    tainted = CTX.model_copy(update={"untrusted_in_turn": True})
    assert (await gate.check(call, spec[1], tainted)).verdict == "confirm"


@pytest.mark.parametrize(
    "text",
    ["Cerca su internet le notizie di oggi", "Che tempo farà domani a Torino, guarda online",
     "Chi ha vinto l'ultimo Gran Premio?", "Quanto costa l'oro oggi?",
     "Quanto vale un bitcoin adesso?", "Che tempo fa?", "Domani piove?", "Pioverà nel weekend?",
     "Previsioni per domani a Milano"],
)  # fmt: skip
def test_router_offers_the_search(text: str) -> None:
    router = ToolRouter(load_registry(web_cfg(True)))
    assert "web_search" in [t.name for t in router.tools_for(text)]
