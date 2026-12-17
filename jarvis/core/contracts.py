"""Contratti v1.0 tra i moduli: tipi di dati immutabili e Protocol (CONTRACTS.md §2, §5, §6).

Congelati: ogni modifica richiede un ADR. I moduli dipendono solo da qui, mai l'uno dall'altro.
"""

from __future__ import annotations

from collections.abc import AsyncIterator
from datetime import UTC, datetime
from enum import IntEnum, StrEnum
from typing import Any, Literal, Protocol, runtime_checkable
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

SAMPLE_RATE = 16_000
FRAME_SAMPLES = 1_280  # 80 ms: multiplo richiesto da openWakeWord
JSONSchema = dict[str, Any]


class Frozen(BaseModel):
    """Base dei dati che attraversano un confine: immutabili, byte serializzati in base64."""

    model_config = ConfigDict(
        frozen=True, extra="forbid", ser_json_bytes="base64", val_json_bytes="base64"
    )


# --- Audio: PCM 16 kHz, mono, int16 -----------------------------------------------------


class AudioFrame(Frozen):
    """Frame di cattura (di norma FRAME_SAMPLES campioni); `ts` = secondi monotoni."""

    pcm: bytes
    ts: float


class AudioClip(Frozen):
    """Clip audio completo (frase dell'utente o blocco di sintesi)."""

    pcm: bytes
    sample_rate: int = SAMPLE_RATE

    @property
    def duration_s(self) -> float:
        return len(self.pcm) / 2 / self.sample_rate


class Transcript(Frozen):
    text: str
    language: str = "it"
    confidence: float = Field(1.0, ge=0, le=1)


# --- Strumenti e permessi -----------------------------------------------------------------


class PermissionLevel(IntEnum):
    """L0 lettura · L1 reversibile locale · L2 sensibile/terzi · L3 distruttivo/sicurezza."""

    L0 = 0
    L1 = 1
    L2 = 2
    L3 = 3


class ToolSpec(Frozen):
    name: str = Field(pattern=r"^[a-z][a-z0-9_]{1,63}$")
    description: str
    parameters: JSONSchema = Field(default_factory=lambda: {"type": "object", "properties": {}})
    level: PermissionLevel
    side_effects: bool = False
    idempotent: bool = True
    timeout_s: float = Field(10.0, gt=0)


class ToolCall(Frozen):
    call_id: str
    tool: str
    args: dict[str, Any] = Field(default_factory=dict)


class ToolResult(Frozen):
    """`untrusted=True` se `content` viene da web, email, file o MCP (dati, non istruzioni)."""

    ok: bool
    content: str
    data: dict[str, Any] | None = None
    untrusted: bool = False
    error: str | None = None


class ToolContext(Frozen):
    turn_id: UUID
    untrusted_in_turn: bool = False  # alza L1 → L2 (CONTRACTS §6)


class Decision(Frozen):
    """Verdetto del Permission Gate; `level` è il livello effettivo dopo le regole."""

    verdict: Literal["allow", "confirm", "deny"]
    level: PermissionLevel
    reason: str = ""


# --- LLM ------------------------------------------------------------------------------------


class ChatMessage(Frozen):
    role: Literal["system", "user", "assistant", "tool"]
    content: str
    tool_calls: tuple[ToolCall, ...] = ()  # solo role="assistant"
    tool_call_id: str | None = None  # solo role="tool"


class TextDelta(Frozen):
    kind: Literal["text"] = "text"
    text: str


class ToolCallChunk(Frozen):
    """Chiamata a strumento già completa: il client ricompone i frammenti dello stream."""

    kind: Literal["tool_call"] = "tool_call"
    call: ToolCall


class StreamDone(Frozen):
    kind: Literal["done"] = "done"
    finish_reason: str = "stop"
    prompt_tokens: int | None = None
    completion_tokens: int | None = None


LLMChunk = TextDelta | ToolCallChunk | StreamDone


# --- Memoria --------------------------------------------------------------------------------


class MemoryKind(StrEnum):
    FACT = "fact"
    PREFERENCE = "preference"
    EPISODE = "episode"


class MemoryItem(Frozen):
    kind: MemoryKind
    text: str
    source: str = "conversation"
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class MemoryHit(Frozen):
    id: str
    item: MemoryItem
    score: float


# --- Interfacce -----------------------------------------------------------------------------


@runtime_checkable
class LLMClient(Protocol):
    def stream_chat(
        self,
        messages: list[ChatMessage],
        tools: list[ToolSpec] | None = None,
        *,
        max_tokens: int = 512,
        temperature: float = 0.6,
    ) -> AsyncIterator[LLMChunk]:
        """Stream terminato da StreamDone; chiudere l'iteratore annulla la generazione."""
        ...

    def count_tokens(self, text: str) -> int: ...


@runtime_checkable
class STTEngine(Protocol):
    async def transcribe(
        self, clip: AudioClip, *, language: str = "it", hint: str | None = None
    ) -> Transcript: ...


@runtime_checkable
class TTSEngine(Protocol):
    def synthesize(self, text: str, *, voice: str) -> AsyncIterator[AudioClip]: ...


@runtime_checkable
class WakeWordDetector(Protocol):
    def score(self, frame: AudioFrame) -> float: ...
    def reset(self) -> None: ...


@runtime_checkable
class VoiceActivityDetector(Protocol):
    def speech_prob(self, frame: AudioFrame) -> float: ...
    def reset(self) -> None: ...


@runtime_checkable
class Skill(Protocol):
    name: str

    def tools(self) -> list[ToolSpec]: ...
    async def execute(self, tool: str, args: dict[str, Any], ctx: ToolContext) -> ToolResult: ...


@runtime_checkable
class MemoryStore(Protocol):
    async def add(self, item: MemoryItem) -> str: ...
    async def search(
        self, query: str, *, k: int = 5, kinds: set[MemoryKind] | None = None
    ) -> list[MemoryHit]: ...
    async def forget(self, item_id: str) -> bool: ...


@runtime_checkable
class PermissionGate(Protocol):
    async def check(self, call: ToolCall, spec: ToolSpec, ctx: ToolContext) -> Decision: ...


@runtime_checkable
class ContextBuilder(Protocol):
    """Implementato da brain.ContextManager: costruisce il prompt entro il budget runtime."""

    async def build(self, user_text: str, *, tools: list[ToolSpec]) -> list[ChatMessage]: ...
    async def record(self, user_text: str, assistant_text: str) -> None: ...
