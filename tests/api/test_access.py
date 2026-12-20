"""Chi può usare l'API (FR-HUD-008): solo l'HUD su questo PC, o la LAN con token."""

from __future__ import annotations

import pytest

from jarvis.api.access import AccessPolicy

LOCAL = "127.0.0.1:8765"


@pytest.mark.parametrize(
    ("client", "headers", "expected"),
    [
        ("127.0.0.1", {"host": LOCAL, "origin": f"http://{LOCAL}"}, None),
        ("127.0.0.1", {"host": "localhost:8765"}, None),  # curl
        ("::1", {"host": "[::1]:8765"}, None),
        ("127.0.0.1", {"host": LOCAL, "origin": "https://sito-ostile.example"}, 403),
        ("127.0.0.1", {"host": LOCAL, "origin": "http://127.0.0.1:9999"}, 403),  # altra porta
        ("127.0.0.1", {"host": LOCAL, "origin": "null"}, 403),  # iframe sandbox, file://
        # DNS rebinding: il dominio dell'attaccante punta a 127.0.0.1
        ("127.0.0.1", {"host": "ostile.example:8765", "origin": "http://ostile.example:8765"}, 403),
        ("192.168.1.9", {"host": "192.168.1.5:8765"}, 401),
        ("192.168.1.9", {"host": "192.168.1.5:8765", "authorization": "Bearer no"}, 401),
        ("192.168.1.9", {"host": "192.168.1.5:8765", "authorization": "Bearer segreto"}, None),
    ],
)
def test_access(client: str, headers: dict[str, str], expected: int | None) -> None:
    policy = AccessPolicy(token="segreto")
    assert policy.check(client=client, headers=headers, cookies={}) == expected


def test_lan_is_closed_without_a_configured_token() -> None:
    policy = AccessPolicy()
    headers = {"host": "192.168.1.5:8765", "authorization": "Bearer "}
    assert policy.check(client="192.168.1.9", headers=headers, cookies={}) == 401


def test_dev_server_only_if_configured() -> None:
    headers = {"host": LOCAL, "origin": "http://localhost:5173"}
    assert AccessPolicy().check(client="127.0.0.1", headers=headers, cookies={}) == 403
    dev = AccessPolicy(dev_origins=("http://localhost:5173",))
    assert dev.check(client="127.0.0.1", headers=headers, cookies={}) is None
