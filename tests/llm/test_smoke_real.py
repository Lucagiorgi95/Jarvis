"""Prova contro il server LLM reale (marker `llm`, esclusa da `make check`)."""

from __future__ import annotations

import pytest

from jarvis.llm.smoke import run


@pytest.mark.llm
async def test_real_server_answers_in_italian() -> None:
    text = await run("Rispondi solo con la parola: ciao")
    assert "ciao" in text.lower()
