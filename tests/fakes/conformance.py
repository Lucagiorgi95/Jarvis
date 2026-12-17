"""Verifica STATICA (mypy --strict) che ogni fake soddisfi il suo Protocol."""

from __future__ import annotations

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

llm: c.LLMClient = FakeLLM()
stt: c.STTEngine = FakeSTT()
tts: c.TTSEngine = FakeTTS()
wake: c.WakeWordDetector = FakeWakeWord()
vad: c.VoiceActivityDetector = FakeVAD()
skill: c.Skill = FakeSkill()
memory: c.MemoryStore = FakeMemoryStore()
gate: c.PermissionGate = FakePermissionGate()
context: c.ContextBuilder = FakeContextBuilder()
