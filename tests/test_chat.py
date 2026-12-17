"""`jarvis chat` con LLM finto (T-106)."""

from __future__ import annotations

import asyncio
from collections.abc import Iterator

import pytest
from typer.testing import CliRunner

from jarvis.app import build_app
from jarvis.chat import ChatSession, run_chat
from jarvis.cli import app as cli_app
from jarvis.core.config import JarvisConfig
from jarvis.core.states import AssistantState
from jarvis.llm.echo import EchoLLM

CFG = JarvisConfig(_env_file=None, app={"log_file": None})  # type: ignore[call-arg]


def scripted(lines: list[str]) -> Iterator[str]:
    yield from lines


def run(lines: list[str]) -> str:
    out: list[str] = []
    feed = scripted(lines)
    run_chat(CFG, fake=True, read=lambda prompt: next(feed), write=out.append)
    return "".join(out)


def test_message_streams_answer() -> None:
    text = run(["ciao Jarvis", "/esci"])
    assert "Jarvis › Ricevuto, Signore: «ciao Jarvis».\n" in text


def test_reset_and_ctx() -> None:
    text = run(["uno", "due", "/ctx", "/reset", "/ctx", "/esci"])
    assert "turni 2" in text
    assert "[nuova conversazione]" in text
    assert text.rstrip().endswith("budget 15360")
    assert "turni 0" in text.split("[nuova conversazione]")[1]


def test_unknown_command_shows_help_and_eof_exits() -> None:
    def read(prompt: str) -> str:
        raise EOFError

    out: list[str] = []
    run_chat(CFG, fake=True, read=read, write=out.append)
    assert "/esci" in "".join(out)
    assert "Comandi:" in run(["/boh", "/esci"])


def test_ctrl_c_at_prompt_exits() -> None:
    def read(prompt: str) -> str:
        raise KeyboardInterrupt

    run_chat(CFG, fake=True, read=read, write=lambda s: None)


async def test_cancel_stops_answer_and_returns_idle() -> None:
    application = build_app(CFG, fake_llm=True)
    application.llm = EchoLLM(delay_s=0.05)
    application.orchestrator._llm = application.llm
    out: list[str] = []
    session = ChatSession(application, out.append)
    task = asyncio.create_task(session.ask("una frase abbastanza lunga da annullare"))
    await asyncio.sleep(0.12)
    await session.cancel()
    await asyncio.wait_for(task, 1)
    assert application.orchestrator.state is AssistantState.IDLE
    assert "[risposta annullata]" in "".join(out)
    assert application.context.stats()["turni"] == 0
    await application.aclose()


def test_cli_chat_fake(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("JARVIS__APP__LOG_FILE", "")
    result = CliRunner().invoke(cli_app, ["chat", "--fake"], input="buongiorno\n/esci\n")
    assert result.exit_code == 0, result.output
    assert "«buongiorno»" in result.output
