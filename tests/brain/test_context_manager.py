"""ContextManager: budget, append-only, riassunto in background (T-105)."""

from __future__ import annotations

from collections.abc import AsyncIterator
from datetime import datetime

import pytest

from jarvis.brain.context_manager import ContextManager
from jarvis.brain.context_utils import italian_now, messages_tokens, truncate_middle
from jarvis.core.config import RuntimeContextSection
from jarvis.core.contracts import ChatMessage, LLMChunk, StreamDone, TextDelta, ToolSpec
from jarvis.core.errors import ConfigError, ExternalServiceError
from tests.fakes import FakeLLM

NOW = datetime(2026, 12, 17, 14, 40)
PERSONA = "Sei Jarvis, assistente personale. " * 10
BUDGET = RuntimeContextSection(total_tokens=2048, response_reserve_tokens=256)
AVAILABLE = 2048 - 256


class SummaryLLM(FakeLLM):
    """Risponde ai riassunti con un testo numerato e registra max_tokens."""

    def __init__(self, fail: bool = False) -> None:
        super().__init__()
        self.fail = fail
        self.max_tokens: list[int] = []
        self.summaries = 0

    async def stream_chat(
        self,
        messages: list[ChatMessage],
        tools: list[ToolSpec] | None = None,
        *,
        max_tokens: int = 512,
        temperature: float = 0.6,
    ) -> AsyncIterator[LLMChunk]:
        self.calls.append(list(messages))
        self.max_tokens.append(max_tokens)
        if messages[0].content.startswith("Riassumi"):
            if self.fail:
                raise ExternalServiceError("giù", service="llm")
            self.summaries += 1
            yield TextDelta(text=f"Riassunto numero {self.summaries}.")
        yield StreamDone()


def manager(llm: FakeLLM, **kw: object) -> ContextManager:
    return ContextManager(llm, BUDGET, persona=PERSONA, clock=lambda: NOW, **kw)  # type: ignore[arg-type]


def count(text: str) -> int:
    return FakeLLM().count_tokens(text)


async def test_two_hundred_turns_never_exceed_budget() -> None:
    llm = SummaryLLM()
    cm = manager(llm)
    for i in range(200):
        msgs = await cm.build(f"domanda {i} " + "parola " * (i % 40), tools=[])
        assert messages_tokens(msgs, count) <= AVAILABLE
        await cm.record(f"domanda {i} " + "parola " * (i % 40), "risposta " * (10 + i % 60))
        if i % 3 == 0:
            await cm.wait_background()
    await cm.aclose()
    assert llm.summaries > 0


async def test_prefix_is_byte_identical_between_turns() -> None:
    cm = manager(SummaryLLM())
    previous: list[ChatMessage] = []
    for i in range(5):
        msgs = await cm.build(f"domanda {i}", tools=[])
        assert msgs[: len(previous)] == previous  # append-only: niente riscritture
        await cm.record(f"domanda {i}", f"risposta {i}")
        previous = [*msgs, ChatMessage(role="assistant", content=f"risposta {i}")]


async def test_time_goes_in_user_message_not_system() -> None:
    msgs = await manager(SummaryLLM()).build("che ore sono?", tools=[])
    assert "[ora: giovedì 17 dicembre 2026, 14:40]" in msgs[-1].content
    assert "14:40" not in msgs[0].content
    assert italian_now(datetime(2027, 1, 4, 9, 5)) == "lunedì 4 gennaio 2027, 09:05"


async def test_summary_in_background_used_next_turn_then_warm_up() -> None:
    llm = SummaryLLM()
    cm = manager(llm)
    i = 0
    while llm.summaries == 0:
        await cm.build(f"domanda {i}", tools=[])
        await cm.record(f"domanda {i}", "risposta lunga " * 60)
        await cm.wait_background()
        i += 1
    msgs = await cm.build("nuova domanda", tools=[])
    assert "Riassunto della conversazione finora:\nRiassunto numero 1." in msgs[0].content
    assert llm.max_tokens[-1] == 1  # riscaldamento della cache dopo il riassunto
    assert len(msgs) >= 1 + 2 * 2 + 1  # restano almeno gli ultimi 2 turni
    await cm.aclose()


async def test_failed_summary_still_frees_budget() -> None:
    llm = SummaryLLM(fail=True)
    cm = manager(llm)
    for i in range(40):
        msgs = await cm.build(f"domanda {i}", tools=[])
        assert messages_tokens(msgs, count) <= AVAILABLE
        await cm.record(f"domanda {i}", "risposta lunga " * 60)
        await cm.wait_background()
    assert cm.summary == ""


async def test_cancelled_turn_is_not_recorded() -> None:
    cm = manager(SummaryLLM())
    await cm.build("prima", tools=[])  # turno annullato: nessun record
    msgs = await cm.build("seconda", tools=[])
    assert len(msgs) == 2
    await cm.record("seconda", "ok")
    msgs = await cm.build("terza", tools=[])
    assert [m.role for m in msgs] == ["system", "user", "assistant", "user"]
    assert msgs[1].content.startswith("seconda")


async def test_long_message_is_truncated_head_and_tail() -> None:
    cm = manager(SummaryLLM())
    long_text = "INIZIO " + "bla " * 3000 + " FINE"
    msgs = await cm.build(long_text, tools=[])
    assert messages_tokens(msgs, count) <= AVAILABLE
    assert msgs[-1].content.startswith("INIZIO")
    assert "FINE" in msgs[-1].content
    assert "token omessi" in msgs[-1].content


def test_truncate_middle_respects_limit() -> None:
    text = "a" * 7000
    out = truncate_middle(text, 100, count)
    assert count(out) <= 110
    assert truncate_middle("corto", 100, count) == "corto"


def test_persona_over_cap_is_config_error() -> None:
    with pytest.raises(ConfigError, match="persona"):
        ContextManager(SummaryLLM(), BUDGET, persona="x" * 10_000)
