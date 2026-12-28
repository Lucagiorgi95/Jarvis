"""Avvio di SearXNG (T-503b) con un finto `searx`: nessuna rete, nessuna installazione."""

from __future__ import annotations

import sys
import time
from pathlib import Path

import pytest

from jarvis.skills import searxng

LOCAL = "http://127.0.0.1:8899"
FAKE = """
import os, pwd, sys, time
def run():
    seen = [os.environ["SEARXNG_PORT"], os.environ.get("JARVIS__SECRET"), sys.stdin.read()]
    with open("seen.tmp", "w") as fh:
        fh.write(repr(seen))
    os.replace("seen.tmp", "seen.txt")
    time.sleep(60)
"""


def test_starts_only_a_local_installed_instance(tmp_path: Path) -> None:
    assert searxng.start(tmp_path, LOCAL) is None  # non installato
    (tmp_path / searxng.PYTHON).parent.mkdir(parents=True)
    (tmp_path / searxng.PYTHON).touch()
    assert searxng.start(tmp_path, "http://nas.local:8888") is None  # lo gestisce qualcun altro


def test_runs_without_jarvis_secrets_and_stops_with_its_stdin(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    (tmp_path / "searx").mkdir()
    (tmp_path / "searx/webapp.py").write_text(FAKE)
    monkeypatch.setattr(searxng, "PYTHON", Path(sys.executable))
    monkeypatch.setenv("JARVIS__SECRET", "x")
    server = searxng.start(tmp_path, LOCAL)
    assert server is not None
    try:
        deadline = time.monotonic() + 15
        while not (tmp_path / "seen.txt").exists() and time.monotonic() < deadline:
            time.sleep(0.02)
        assert (tmp_path / "seen.txt").read_text() == "['8899', None, '']"
        server.communicate(timeout=5)
        assert server.returncode == 0
    finally:
        server.kill()
