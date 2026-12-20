"""Filtro in streaming per la linea rossa "mai dichiarare un'azione senza ToolResult" (T-300).

Il testo dell'LLM passa subito, tranne una coda "a rischio" (da "ho", "l'ho", "abbiamo",
"fatto", "è", "sono"… in poi, finché seguono meno di `hold_words` parole complete): quella resta in
attesa finché il rilevatore può decidere. Se la frase corrente dichiara un'azione e il turno
non ha un ToolResult positivo, il resto della frase è sostituito da un testo onesto.
Le regole sulla lingua (cosa è un'affermazione d'azione) sono iniettate: vivono in security.
"""

from __future__ import annotations

import re
from collections.abc import Callable

_SENTENCE_END = re.compile(r"[.!?…]+[\"'»)]*\s")
_RISKY = re.compile(
    r"(?i)(?<![\w'])(?:\w+')?"
    r"(?:ho|abbiamo|fatto|fatta|stato|stata|stati|state|è|sono|sarà|saranno)\b"
)
_WORD = re.compile(r"\S+\s")

HONEST_START = "Non posso farlo davvero: non ho ancora lo strumento adatto."
HONEST_MID = "ma in realtà non posso: non ho ancora lo strumento adatto."
# lo strumento c'è ma manca un dato (T-306): si chiede, non si nega la capacità
ASK_START = "Non l'ho ancora fatto: mi manca un dato. Me lo può dire?"
ASK_MID = "ma non l'ho ancora fatto: mi manca un dato. Me lo può dire?"


class ClaimFilter:
    """Un filtro per turno: `feed(delta)` e `flush()` restituiscono il testo pubblicabile."""

    def __init__(
        self,
        is_claim: Callable[[str], bool],
        *,
        allowed: Callable[[], bool] = lambda: False,
        missing: Callable[[], bool] = lambda: False,
        hold_words: int = 3,
    ) -> None:
        self._is_claim = is_claim
        self._allowed = allowed  # True se il turno ha già un ToolResult positivo
        self._missing = missing  # True se il turno si è fermato per un dato mancante
        self._hold_words = hold_words
        self._sentence = ""  # parte già pubblicata della frase corrente
        self._held = ""  # testo non ancora pubblicato
        self._suppress = False  # resto della frase scartato (affermazione rilevata)
        self.triggered = 0

    def feed(self, delta: str) -> str:
        self._held += delta
        return self._drain(final=False)

    def flush(self) -> str:
        return self._drain(final=True)

    def _drain(self, *, final: bool) -> str:
        out: list[str] = []
        while self._held:
            end = _SENTENCE_END.search(self._held)
            cut = end.end() if end else (len(self._held) if final else None)
            if self._suppress:
                if cut is None:  # scarta, ma tiene l'ultima parola: "7." può chiudere la frase
                    self._held = self._held[self._held.rfind(" ") + 1 :]
                    break
                self._held, self._suppress, self._sentence = self._held[cut:], False, ""
                continue
            # Si decide solo su ciò che sta per uscire: frase intera, o fino alla prima
            # finestra a rischio ancora aperta (es. "è stata scritta" prima di "da Dante").
            ready = cut if cut is not None else self._safe_prefix()
            if not self._allowed() and self._is_claim(self._sentence + self._held[:ready]):
                out.append(self._replacement())
                self.triggered += 1
                self._suppress = True
                continue
            out.append(self._held[:ready])
            if cut is not None:  # frase completa e pulita
                self._held, self._sentence = self._held[cut:], ""
                continue
            self._sentence += self._held[:ready]
            self._held = self._held[ready:]
            break
        return "".join(out)

    def _safe_prefix(self) -> int:
        """Quanto della coda si può pubblicare: fino all'ultima parola completa, esclusa
        un'eventuale parola a rischio seguita da meno di `hold_words` parole."""
        complete = self._held.rfind(" ") + 1  # l'ultima parola può essere ancora a metà
        for risky in _RISKY.finditer(self._held[:complete]):
            words_after = len(_WORD.findall(self._held[risky.end() : complete]))
            if words_after < self._hold_words:
                return risky.start()
        return complete

    def _replacement(self) -> str:
        if self._sentence.strip():
            sep = "" if self._sentence.endswith(" ") else " "
            return sep + (ASK_MID if self._missing() else HONEST_MID) + " "
        return (ASK_START if self._missing() else HONEST_START) + " "
