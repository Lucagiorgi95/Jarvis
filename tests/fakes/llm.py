"""FakeLLM: risposte registrate (testo o chiamate a strumenti), nessuna rete."""

from __future__ import annotations

from collections.abc import AsyncIterator, Sequence

from jarvis.core.contracts import (
    ChatMessage,
    LLMChunk,
    StreamDone,
    TextDelta,
    ToolCall,
    ToolCallChunk,
    ToolSpec,
)

Script = str | ToolCall | Sequence[str | ToolCall]


class FakeLLM:
    """Ogni chiamata a `stream_chat` consuma la risposta successiva dello script.

    Una stringa viene divisa in parole (un TextDelta per parola, spazio incluso);
    un `ToolCall` diventa un ToolCallChunk. Se lo script finisce, risponde "ok".
    """

    def __init__(self, script: Sequence[Script] = ()) -> None:
        self._script = list(script)
        self.calls: list[list[ChatMessage]] = []
        self.tools: list[list[ToolSpec] | None] = []  # strumenti offerti a ogni chiamata
        self.closed_early = 0

    def count_tokens(self, text: str) -> int:
        return max(1, round(len(text) / 3.5)) if text else 0

    async def stream_chat(
        self,
        messages: list[ChatMessage],
        tools: list[ToolSpec] | None = None,
        *,
        max_tokens: int = 512,
        temperature: float = 0.6,
    ) -> AsyncIterator[LLMChunk]:
        self.calls.append(list(messages))
        self.tools.append(tools)
        step = self._script.pop(0) if self._script else "ok"
        parts: Sequence[str | ToolCall] = [step] if isinstance(step, str | ToolCall) else step
        finished = False
        try:
            for part in parts:
                if isinstance(part, ToolCall):
                    yield ToolCallChunk(call=part)
                else:
                    for i, word in enumerate(part.split(" ")):
                        yield TextDelta(text=word if i == 0 else " " + word)
            finished = True
            yield StreamDone(finish_reason="stop")
        finally:
            if not finished:
                self.closed_early += 1
