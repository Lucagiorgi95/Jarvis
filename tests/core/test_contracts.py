"""Tipi di dati e fake dei contratti (T-004)."""

from __future__ import annotations

from uuid import uuid4

import pytest
from pydantic import ValidationError

from jarvis.core import contracts as c
from tests.fakes import (
    FakeContextBuilder,
    FakeLLM,
    FakeMemoryStore,
    FakePermissionGate,
    FakeSkill,
    FakeSTT,
    FakeTTS,
    FakeVAD,
    FakeWakeWord,
)

PAIRS = [
    (FakeLLM(), c.LLMClient),
    (FakeSTT(), c.STTEngine),
    (FakeTTS(), c.TTSEngine),
    (FakeWakeWord(), c.WakeWordDetector),
    (FakeVAD(), c.VoiceActivityDetector),
    (FakeSkill(), c.Skill),
    (FakeMemoryStore(), c.MemoryStore),
    (FakePermissionGate(), c.PermissionGate),
    (FakeContextBuilder(), c.ContextBuilder),
]


@pytest.mark.parametrize(("fake", "proto"), PAIRS)
def test_fakes_satisfy_protocols_at_runtime(fake: object, proto: type) -> None:
    assert isinstance(fake, proto)


def test_audio_clip_duration() -> None:
    assert c.AudioClip(pcm=b"\x00\x00" * 16000).duration_s == pytest.approx(1.0)


def test_tool_name_must_be_snake_case() -> None:
    with pytest.raises(ValidationError):
        c.ToolSpec(name="Get-Time", description="x", level=c.PermissionLevel.L0)


async def test_fake_llm_streams_text_then_done() -> None:
    llm = FakeLLM(["Buongiorno Signore"])
    chunks = [ch async for ch in llm.stream_chat([c.ChatMessage(role="user", content="ciao")])]
    text = "".join(ch.text for ch in chunks if isinstance(ch, c.TextDelta))
    assert text == "Buongiorno Signore"
    assert isinstance(chunks[-1], c.StreamDone)


async def test_fake_llm_tool_call_and_early_close() -> None:
    call = c.ToolCall(call_id="1", tool="get_time")
    llm = FakeLLM([[call], "uno due tre"])
    first = [ch async for ch in llm.stream_chat([])]
    assert isinstance(first[0], c.ToolCallChunk)
    stream = llm.stream_chat([])
    await anext(stream)
    await stream.aclose()  # type: ignore[attr-defined]
    assert llm.closed_early == 1


async def test_fake_gate_escalates_untrusted_l1() -> None:
    spec = FakeSkill(c.PermissionLevel.L1).tools()[0]
    call = c.ToolCall(call_id="1", tool="echo")
    trusted = await FakePermissionGate().check(call, spec, c.ToolContext(turn_id=uuid4()))
    untrusted = await FakePermissionGate().check(
        call, spec, c.ToolContext(turn_id=uuid4(), untrusted_in_turn=True)
    )
    assert trusted.verdict == "allow"
    assert (untrusted.verdict, untrusted.level) == ("confirm", c.PermissionLevel.L2)
