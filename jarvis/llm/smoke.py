"""Prova reale del client: `uv run python -m jarvis.llm.smoke "Ciao, chi sei?"`."""

from __future__ import annotations

import asyncio
import sys
import time

from jarvis.core.config import load
from jarvis.core.contracts import ChatMessage, StreamDone, TextDelta
from jarvis.llm.openai_compat import OpenAICompatClient


async def run(prompt: str) -> str:
    """Stampa la risposta in streaming e restituisce il testo completo."""
    client = OpenAICompatClient(load().llm)
    messages = [
        ChatMessage(role="system", content="Sei Jarvis. Rispondi in una frase."),
        ChatMessage(role="user", content=prompt),
    ]
    start, text = time.monotonic(), ""
    try:
        async for chunk in client.stream_chat(messages, max_tokens=120):
            if isinstance(chunk, TextDelta):
                text += chunk.text
                sys.stdout.write(chunk.text)
                sys.stdout.flush()
            elif isinstance(chunk, StreamDone):
                sys.stdout.write(
                    f"\n[{(time.monotonic() - start) * 1000:.0f} ms, "
                    f"{chunk.completion_tokens} token]\n"
                )
    finally:
        await client.aclose()
    return text


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
    asyncio.run(run(" ".join(sys.argv[1:]) or "Ciao, chi sei?"))
