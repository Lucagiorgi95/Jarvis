"""Dati inventati (FR-BRN-007, T-306): un argomento indispensabile deve venire dall'utente.

Il 9B riempie da solo ciò che manca ("metti un timer" → 15 minuti). Nello schema di uno
strumento la chiave `x-from-user` dice che tipo di dato l'utente deve aver detto:
`number` (quantità o orario), `time` (anche "domani", "stasera"), `text` (un nome). Se il
valore non ha riscontro nelle sue parole, la chiamata non parte e Jarvis fa una domanda.
"""

from __future__ import annotations

import re
from typing import Any

from jarvis.core.contracts import ToolCall, ToolSpec

SOURCE_KEY = "x-from-user"
MISSING = {"missing_input": True}  # ToolResult.data: lo strumento stesso segnala il dato mancante
KINDS = ("number", "time", "text")
_NOTE = re.compile(r"\[[^\]]*\]")  # "[ora: …]": aggiunta dal ContextManager, non detta dall'utente
_NUMBER = re.compile(
    r"\d|\b(zero|due|tre|quattro|cinque|sei|sette|otto|nove|dieci|undici|dodici|tredici|"
    r"quattordici|quindici|sedici|dicia\w+|vent\w+|trent\w+|quarant\w+|cinquant\w+|sessant\w+|"
    r"settant\w+|ottant\w+|novant\w+|cento\w*|mezz\w+|metà|massimo|minimo|quarti?|"
    r"una? (ora|minuto|minutino|secondo|giorno|settimana))\b|\b(un|l|all|dell)['’](ora|una)\b",
    re.IGNORECASE,
)
_WHEN = re.compile(
    r"\b(oggi|domani|dopodomani|stasera|stanotte|stamattina|mattin\w+|pomeriggio|sera|"
    r"(lune|marte|mercole|giove|vener)d[iì]|sabato|domenica|prossim\w+|week-?end|"
    r"(genna|febbra)io|marzo|aprile|maggio|giugno|luglio|agosto|(settem|otto|novem|dicem)bre)\b",
    re.IGNORECASE,
)
_WORD = re.compile(r"\w{2,}")
_STEM = 5


def has_number(text: str) -> bool:
    """Cifre, numeri in lettere o quantità ("mezz'ora", "metà")."""
    return bool(_NUMBER.search(text))


def _stems(text: str) -> set[str]:
    return {w[:_STEM] for w in _WORD.findall(text.lower())}


def _grounded(kind: str, value: Any, said: str, context: str, generic: set[str]) -> bool:
    if kind == "number":
        return bool(_NUMBER.search(said))
    if kind == "time":
        return bool(_NUMBER.search(said) or _WHEN.search(said))
    # nome: almeno una parola detta dall'utente che non sia il tipo di cosa ("il programma")
    return bool((_stems(str(value)) - generic) & _stems(f"{said} {context}"))


def invented_args(call: ToolCall, spec: ToolSpec, said: str, context: str = "") -> list[str]:
    """Argomenti valorizzati dal modello senza riscontro in `said` (parole dell'utente per
    questa richiesta) o, solo per i nomi, in `context` (scambio precedente: "spegnila")."""
    said, context = _NOTE.sub(" ", said), _NOTE.sub(" ", context)
    generic = _stems(f"{spec.name.replace('_', ' ')} {spec.description}")
    missing = []
    for name, prop in spec.parameters.get("properties", {}).items():
        kind = prop.get(SOURCE_KEY)
        if kind is None or call.args.get(name) in (None, ""):
            continue
        if not _grounded(kind, call.args[name], said, context, generic):
            missing.append(str(prop.get("description", name)))
    return missing


class RequestMemory:
    """Richiesta rimasta in sospeso per un dato mancante: la risposta ("in cucina", "5 minuti")
    da sola non richiama lo strumento, quindi al turno dopo si ripropongono gli stessi."""

    def __init__(self) -> None:
        self._open: tuple[str, list[ToolSpec]] | None = None
        self.context = ""  # ultimo scambio, per i riferimenti ("spegnila")

    def begin(self, text: str, specs: list[ToolSpec]) -> tuple[str, list[ToolSpec]]:
        """(parole dell'utente per questa richiesta, strumenti da offrire)."""
        pending, self._open = self._open, None
        if pending is None:
            return text, specs
        said, previous = pending
        names = {s.name for s in previous}
        return f"{said} {text}", [*previous, *(s for s in specs if s.name not in names)]

    def end(
        self, text: str, answer: str, said: str, specs: list[ToolSpec], *, missing: bool
    ) -> None:
        self.context = f"{text} {answer}"
        self._open = (said, specs) if missing else None
