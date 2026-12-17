"""EchoLLM: LLM finto per `jarvis chat --fake` (nessun server, risposta deterministica)."""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator

from jarvis.core.contracts import ChatMessage, LLMChunk, StreamDone, TextDelta, ToolSpec


class EchoLLM:
    """Ripete l'ultimo messaggio dell'utente, parola per parola."""

    def __init__(self, delay_s: float = 0.0) -> None:
        self._delay_s = delay_s

    def count_tokens(self, text: str) -> int:
        return round(len(text) / 3.5) if text else 0

    async def stream_chat(
        self,
        messages: list[ChatMessage],
        tools: list[ToolSpec] | None = None,
        *,
        max_tokens: int = 512,
        temperature: float = 0.6,
    ) -> AsyncIterator[LLMChunk]:
        last = next((m.content for m in reversed(messages) if m.role == "user"), "")
        said = last.split("\n\n[ora:", 1)[0].strip()
        for i, word in enumerate(f"Ricevuto, Signore: «{said}».".split(" ")[:max_tokens]):
            if self._delay_s:
                await asyncio.sleep(self._delay_s)
            yield TextDelta(text=word if i == 0 else " " + word)
        yield StreamDone()
