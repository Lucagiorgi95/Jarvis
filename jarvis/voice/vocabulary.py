"""Correzione a posteriori della trascrizione con il vocabolario personale (FR-VOC-004)."""

from __future__ import annotations

import re
from difflib import SequenceMatcher

_TOKEN = re.compile(r"\w+(?:'\w+)?", re.UNICODE)


def _similar(a: str, b: str) -> float:
    return SequenceMatcher(None, a.lower(), b.lower()).ratio()


def apply_vocabulary(text: str, vocabulary: list[str], threshold: float = 0.85) -> str:
    """Sostituisce le sequenze di parole molto simili a una voce del vocabolario.

    Lavora per n-grammi della stessa lunghezza della voce (es. "Giulia Bianchi" = 2 parole);
    lascia intatta la punteggiatura. Le voci più lunghe hanno la precedenza.
    """
    if not vocabulary or not text:
        return text
    tokens = list(_TOKEN.finditer(text))
    replacements: list[tuple[int, int, str]] = []
    used: set[int] = set()
    for entry in sorted(vocabulary, key=lambda e: -len(e.split())):
        n = len(entry.split())
        for i in range(len(tokens) - n + 1):
            span = range(i, i + n)
            if used.intersection(span):
                continue
            start, end = tokens[i].start(), tokens[i + n - 1].end()
            candidate = " ".join(t.group(0) for t in tokens[i : i + n])
            if candidate != entry and _similar(candidate, entry) >= threshold:
                replacements.append((start, end, entry))
                used.update(span)
    for start, end, entry in sorted(replacements, reverse=True):
        text = text[:start] + entry + text[end:]
    return text
