"""Taglio in proposizioni del testo in streaming: il TTS parte alla prima proposizione."""

from __future__ import annotations

import re

_HARD_END = re.compile(r"[.!?…;:]+[\"'»)]*(?=\s)")  # fine frase seguita da spazio (no "3.5")
_COMMA = re.compile(r",(?=\s)")


class ClauseSplitter:
    """Accumula i delta e restituisce le proposizioni complete appena disponibili."""

    def __init__(self, max_words_before_comma: int = 12) -> None:
        self._buf = ""
        self._max_words = max_words_before_comma

    def feed(self, delta: str) -> list[str]:
        self._buf += delta
        out: list[str] = []
        while (cut := self._next_cut()) is not None:
            clause, self._buf = self._buf[:cut].strip(), self._buf[cut:]
            if clause:
                out.append(clause)
        return out

    def flush(self) -> list[str]:
        rest, self._buf = self._buf.strip(), ""
        return [rest] if rest else []

    def reset(self) -> None:
        self._buf = ""

    def _next_cut(self) -> int | None:
        if match := _HARD_END.search(self._buf):
            return match.end()
        if len(self._buf.split()) > self._max_words:
            commas = [m.end() for m in _COMMA.finditer(self._buf)]
            if commas:
                return commas[-1]
        return None
