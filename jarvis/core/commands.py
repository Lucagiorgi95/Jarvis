"""Frasi che agiscono subito, senza passare dall'LLM: stop (FR-BRN-005) e privacy (FR-SEC-008)."""

from __future__ import annotations

import re

STOP_PHRASES = frozenset({
    "stop", "basta", "basta così", "annulla", "zitto", "silenzio", "fermati", "ferma",
    "smettila", "lascia stare", "lascia perdere", "niente", "non importa",
})  # fmt: skip
PRIVATE_ON = frozenset({
    "modalità privata", "attiva modalità privata", "attiva la modalità privata",
    "entra in modalità privata", "passa in modalità privata", "smetti di ascoltare",
    "non ascoltare", "spegni il microfono",
})  # fmt: skip
PRIVATE_OFF = frozenset({
    "disattiva modalità privata", "disattiva la modalità privata", "esci dalla modalità privata",
    "fine modalità privata", "torna ad ascoltare", "riaccendi il microfono",
    "accendi il microfono",
})  # fmt: skip
PRIVATE_ON_TEXT = "Modalità privata attiva: microfono spento. Si riattiva dall'interfaccia."
PRIVATE_OFF_TEXT = "Modalità privata disattivata: sono di nuovo in ascolto."


def _phrase(text: str) -> str:
    """Testo senza punteggiatura, nome iniziale e cortesie finali."""
    words = re.sub(r"[^\w\s]", " ", text.lower()).split()
    while words and words[0] in {"hey", "ehi", "jarvis"}:
        words.pop(0)
    phrase = " ".join(words).removesuffix(" per favore").removesuffix(" grazie")
    return phrase.removesuffix(" jarvis")


def is_stop_command(text: str) -> bool:
    """ "Basta!", "Jarvis, stop.", "annulla per favore" → True; "basta zucchero?" → False."""
    return _phrase(text) in STOP_PHRASES


def privacy_command(text: str) -> bool | None:
    """True = attiva la modalità privata, False = disattivala, None = altra richiesta."""
    phrase = _phrase(text)
    if phrase in PRIVATE_ON:
        return True
    return False if phrase in PRIVATE_OFF else None
