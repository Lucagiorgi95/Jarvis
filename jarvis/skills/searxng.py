"""Avvia SearXNG su questo PC per la skill `web` (ADR-014).

È un processo separato, con il suo ambiente Python: SearXNG è AGPL e non entra nel codice di
Jarvis. Lo installa `scripts/setup_models.py` in `<models_dir>/searxng`.
"""

from __future__ import annotations

import os
import secrets
import subprocess
from pathlib import Path
from urllib.parse import urlsplit

import structlog

log = structlog.get_logger(__name__)

PYTHON = Path(".venv/Scripts/python.exe")
SETTINGS = Path(__file__).with_suffix(".yml")

# `pwd` non esiste su Windows: SearXNG lo usa solo per un messaggio d'errore di Valkey.
# stdin è il guinzaglio: si chiude quando Jarvis esce, anche per un crash, e SearXNG si ferma.
# Va letto da un duplicato: su Windows una lettura in attesa blocca chi eredita lo stesso stdin.
LAUNCH = """
import os, sys, threading, types
sys.modules["pwd"] = types.ModuleType("pwd")
leash = os.dup(0)
os.dup2(os.open(os.devnull, os.O_RDONLY), 0)
threading.Thread(target=lambda: (os.read(leash, 1), os._exit(0)), daemon=True).start()
from searx.webapp import run
run()
"""


def start(root: Path, url: str) -> subprocess.Popen[bytes] | None:
    """Avvia l'istanza in `root` senza aspettarla; None se `url` è altrove o non è installata."""
    address = urlsplit(url)
    if address.hostname not in ("127.0.0.1", "localhost"):
        return None
    root = root.resolve()
    if not (root / PYTHON).exists():
        log.warning("searxng_not_installed", fix="uv run python scripts/setup_models.py")
        return None
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith("JARVIS")}
    env |= {
        "PYTHONUTF8": "1",
        "SEARXNG_BIND_ADDRESS": "127.0.0.1",
        "SEARXNG_PORT": str(address.port or 80),
        "SEARXNG_SECRET": secrets.token_hex(32),
        "SEARXNG_SETTINGS_PATH": str(SETTINGS),
    }
    return subprocess.Popen(
        [root / PYTHON, "-c", LAUNCH],
        cwd=root,
        env=env,
        stdin=subprocess.PIPE,
        stdout=subprocess.DEVNULL,  # i log contengono le parole cercate
        stderr=subprocess.DEVNULL,
    )
