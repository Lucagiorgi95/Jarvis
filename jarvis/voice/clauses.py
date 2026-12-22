"""Taglio in proposizioni del testo in streaming: il TTS parte alla prima proposizione."""

from __future__ import annotations

import re

_HARD_END = re.compile(r"[.!?…;:]+[\"'»)]*(?=\s)")  # fine frase seguita da spazio (no "3.5")
_COMMA = re.compile(r",(?=\s)")
# Parole davanti a cui una pausa suona naturale (congiunzioni, preposizioni): per il primo pezzo
_BREAK_WORDS = """e ed o ma però perché che se quando mentre dove come di da a in con su per tra fra
del della dei degli delle al alla ai agli alle dal dalla nel nella nei sul sulla"""
_BREAK_BEFORE = frozenset(_BREAK_WORDS.split())


class ClauseSplitter:
    """Accumula i delta e restituisce le proposizioni complete appena disponibili.

    Il primo pezzo di ogni enunciato si taglia anche alla prima virgola (se ha almeno
    `first_comma_min_words` parole): il TTS parte prima e il resto si sintetizza mentre
    il primo suona (T-209: è il pezzo che decide la latenza percepita)."""

    def __init__(
        self,
        max_words_before_comma: int = 12,
        first_comma_min_words: int = 3,
        first_break_min_words: int = 5,
    ) -> None:
        self._buf = ""
        self._max_words = max_words_before_comma
        self._first_min = first_comma_min_words
        self._first_break = first_break_min_words  # 0 = disattivato
        self._first = True

    @classmethod
    def whole_sentences(cls) -> ClauseSplitter:
        """Per i motori in streaming: il primo audio non dipende dalla lunghezza della frase, e
        una frase intera ha un'intonazione naturale. Virgola solo nelle frasi lunghissime."""
        return cls(max_words_before_comma=30, first_comma_min_words=1000, first_break_min_words=0)

    def feed(self, delta: str) -> list[str]:
        self._buf += delta
        out: list[str] = []
        while (cut := self._next_cut()) is not None:
            clause, self._buf = self._buf[:cut].strip(), self._buf[cut:]
            if clause:
                out.append(clause)
                self._first = False
        return out

    def flush(self) -> list[str]:
        """Fine enunciato: restituisce il resto; il prossimo pezzo torna "primo"."""
        rest, self._buf = self._buf.strip(), ""
        self._first = True
        return [rest] if rest else []

    def reset(self) -> None:
        self._buf = ""
        self._first = True

    def _next_cut(self) -> int | None:
        if match := _HARD_END.search(self._buf):
            return match.end()
        comma = _COMMA.search(self._buf) if self._first else None
        if comma and len(self._buf[: comma.start()].split()) >= self._first_min:
            return comma.end()
        if self._first and self._first_break and (cut := self._natural_break()) is not None:
            return cut
        if len(self._buf.split()) > self._max_words:
            commas = [m.end() for m in _COMMA.finditer(self._buf)]
            if commas:
                return commas[-1]
        return None

    def _natural_break(self) -> int | None:
        """Primo pezzo senza virgola: taglia davanti a "da", "che", "per"… dopo N parole."""
        words = list(re.finditer(r"\S+(?=\s)", self._buf))  # solo parole già complete
        for i, word in enumerate(words):
            if i >= self._first_break and word.group().lower() in _BREAK_BEFORE:
                return word.start()
        return None
