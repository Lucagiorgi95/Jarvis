"""Chi può parlare con l'API (FR-HUD-008, NFR-SEC-001).

- Da questo PC: nessun token, ma `Host` deve essere locale (contro il DNS rebinding) e una
  pagina web deve venire dall'HUD stesso: senza il controllo di `Origin` qualunque sito aperto
  nel browser potrebbe collegarsi al WebSocket e comandare Jarvis.
- Dalla rete: solo se l'API ascolta sulla LAN e con il token (header, cookie o `?token=`).
"""

from __future__ import annotations

import hmac
from collections.abc import Mapping
from dataclasses import dataclass
from ipaddress import ip_address
from urllib.parse import urlsplit

COOKIE = "jarvis_token"


def is_loopback(host: str) -> bool:
    if host == "localhost":
        return True
    try:
        return ip_address(host.strip("[]")).is_loopback
    except ValueError:
        return False


def _hostname(netloc: str) -> str:
    return urlsplit(f"//{netloc}").hostname or ""


@dataclass(frozen=True)
class AccessPolicy:
    """`check` restituisce None se la richiesta è ammessa, altrimenti il codice HTTP."""

    token: str | None = None
    dev_origins: tuple[str, ...] = ()  # server di sviluppo di Vite

    def check(
        self,
        *,
        client: str,
        headers: Mapping[str, str],
        cookies: Mapping[str, str],
        query_token: str | None = None,
    ) -> int | None:
        host, origin = headers.get("host", ""), headers.get("origin")
        foreign = origin is not None and urlsplit(origin).netloc != host
        if foreign and origin not in self.dev_origins:
            return 403
        if is_loopback(client):
            return None if is_loopback(_hostname(host)) else 403
        bearer = headers.get("authorization", "").removeprefix("Bearer ").strip()
        given = bearer or query_token or cookies.get(COOKIE, "")
        return None if self.token_ok(given) else 401

    def token_ok(self, given: str) -> bool:
        return bool(self.token) and hmac.compare_digest(given.encode(), str(self.token).encode())
