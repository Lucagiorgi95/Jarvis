"""Fake minimali, uno per ogni Protocol di `jarvis.core.contracts` (usati nei test)."""

from tests.fakes.llm import FakeLLM
from tests.fakes.others import (
    FakeContextBuilder,
    FakeMemoryStore,
    FakePermissionGate,
    FakeSkill,
    FakeSTT,
    FakeTTS,
    FakeVAD,
    FakeWakeWord,
)

__all__ = [
    "FakeContextBuilder",
    "FakeLLM",
    "FakeMemoryStore",
    "FakePermissionGate",
    "FakeSTT",
    "FakeSkill",
    "FakeTTS",
    "FakeVAD",
    "FakeWakeWord",
]
