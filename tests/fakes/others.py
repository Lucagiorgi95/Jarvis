"""Fake per voce, strumenti, memoria, permessi e contesto."""

from __future__ import annotations

from collections.abc import AsyncIterator, Sequence
from typing import Any, Literal

from jarvis.core.contracts import (
    AudioClip,
    AudioFrame,
    ChatMessage,
    Decision,
    MemoryHit,
    MemoryItem,
    MemoryKind,
    PermissionLevel,
    ToolCall,
    ToolContext,
    ToolResult,
    ToolSpec,
    Transcript,
)

Verdict = Literal["allow", "confirm", "deny"]


class FakeSTT:
    def __init__(self, texts: Sequence[str] = ("che ore sono",)) -> None:
        self._texts = list(texts)

    async def transcribe(
        self, clip: AudioClip, *, language: str = "it", hint: str | None = None
    ) -> Transcript:
        text = self._texts.pop(0) if self._texts else ""
        return Transcript(text=text, language=language, confidence=0.9)


class FakeTTS:
    """Un clip di silenzio di 100 ms per ogni chiamata."""

    def __init__(self) -> None:
        self.spoken: list[str] = []

    async def synthesize(self, text: str, *, voice: str) -> AsyncIterator[AudioClip]:
        self.spoken.append(text)
        yield AudioClip(pcm=b"\x00\x00" * 1600)


class FakeWakeWord:
    def __init__(self, scores: Sequence[float] = ()) -> None:
        self._scores = list(scores)

    def score(self, frame: AudioFrame) -> float:
        return self._scores.pop(0) if self._scores else 0.0

    def reset(self) -> None:
        self._scores.clear()


class FakeVAD:
    def __init__(self, probs: Sequence[float] = ()) -> None:
        self._probs = list(probs)

    def speech_prob(self, frame: AudioFrame) -> float:
        return self._probs.pop(0) if self._probs else 0.0

    def reset(self) -> None:
        self._probs.clear()


class FakeSkill:
    """Skill `echo` di livello configurabile: restituisce gli argomenti ricevuti."""

    name = "fake"

    def __init__(self, level: PermissionLevel = PermissionLevel.L0) -> None:
        self.level = level
        self.executed: list[tuple[str, dict[str, Any]]] = []

    def tools(self) -> list[ToolSpec]:
        params = {"type": "object", "properties": {"text": {"type": "string"}}}
        return [
            ToolSpec(
                name="echo", description="Ripete il testo", parameters=params, level=self.level
            )
        ]

    async def execute(self, tool: str, args: dict[str, Any], ctx: ToolContext) -> ToolResult:
        self.executed.append((tool, args))
        return ToolResult(ok=True, content=str(args.get("text", "")))


class FakeMemoryStore:
    """Memoria in RAM con ricerca per sottostringa."""

    def __init__(self) -> None:
        self.items: dict[str, MemoryItem] = {}

    async def add(self, item: MemoryItem) -> str:
        item_id = f"m{len(self.items) + 1}"
        self.items[item_id] = item
        return item_id

    async def search(
        self, query: str, *, k: int = 5, kinds: set[MemoryKind] | None = None
    ) -> list[MemoryHit]:
        hits = [
            MemoryHit(id=i, item=it, score=1.0)
            for i, it in self.items.items()
            if query.lower() in it.text.lower() and (kinds is None or it.kind in kinds)
        ]
        return hits[:k]

    async def forget(self, item_id: str) -> bool:
        return self.items.pop(item_id, None) is not None


class FakePermissionGate:
    """L0–L1 allow, L2 confirm, L3 deny; i contenuti non fidati alzano L1 a L2."""

    async def check(self, call: ToolCall, spec: ToolSpec, ctx: ToolContext) -> Decision:
        level = spec.level
        if ctx.untrusted_in_turn and level == PermissionLevel.L1:
            level = PermissionLevel.L2
        verdicts: dict[int, Verdict] = {0: "allow", 1: "allow", 2: "confirm", 3: "deny"}
        return Decision(verdict=verdicts[int(level)], level=level)


class FakeContextBuilder:
    """System prompt fisso + storia completa (nessun budget)."""

    def __init__(self, system: str = "Sei Jarvis.") -> None:
        self.history: list[ChatMessage] = [ChatMessage(role="system", content=system)]

    async def build(self, user_text: str, *, tools: list[ToolSpec]) -> list[ChatMessage]:
        return [*self.history, ChatMessage(role="user", content=user_text)]

    async def record(self, user_text: str, assistant_text: str) -> None:
        self.history += [
            ChatMessage(role="user", content=user_text),
            ChatMessage(role="assistant", content=assistant_text),
        ]
