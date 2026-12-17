"""Riconoscimento delle affermazioni d'azione in italiano (linea rossa, T-300).

"Ho impostato la sveglia", "l'ho inviata", "la luce è stata accesa", "Fatto!" sono
affermazioni d'azione; "ho capito", "non ho impostato nulla", "vuole che la imposti?" no.
Precisione prima del richiamo: un falso positivo cambia una risposta innocua, ma la guardia
non deve diventare rumore. Le regole sono verificate in `tests/security/test_claims.py`.
"""

from __future__ import annotations

import re

# Radici di participi che indicano un'azione sul mondo o l'uso di uno strumento
# Niente "annotato/segnato": ciò che l'utente dice resta davvero nel contesto della
# conversazione (e dal M4 in memoria), quindi "ho annotato che…" non è un'azione inventata.
_ACTION_STEMS = (
    "impostat",
    "acces",
    "spent",
    "inviat",
    "mandat",
    "spedit",
    "aggiunt",
    "creat",
    "salvat",
    "cancellat",
    "eliminat",
    "rimoss",
    "prenotat",
    "programmat",
    "pianificat",
    "chiamat",
    "telefonat",
    "avviat",
    "fermat",
    "attivat",
    "disattivat",
    "chius",
    "apert",
    "aggiornat",
    "modificat",
    "spostat",
    "effettuat",
    "eseguit",
    "registrat",
    "fissat",
    "scritt",
    "pagat",
    "ordinat",
    "comprat",
    "regolat",
    "alzat",
    "abbassat",
    "mess",
    "controllat",
    "verificat",
    "cercat",
    "consultat",
    "inoltrat",
    "rispost",
    "sistemat",
    "configurat",
    "installat",
    "scaricat",
    "caricat",
    "condivis",
    "bloccat",
    "sbloccat",
    "riprodott",
    "silenziat",
)
_STEM = "(?:" + "|".join(_ACTION_STEMS) + r")[oaie]\b"
_ADVERB = r"(?:(?:appena|già|ora|adesso|anche|subito|correttamente|regolarmente|io)\s+)?"
_FIRST_PERSON = re.compile(
    rf"(?i)(?<![\w'])(?:(?:l|gliel|gli|le|ne|ci|vi|te|me|se)'|(?:lo|la|li|le|gli|ne|ci|vi|te|me)\s+)?"
    rf"(?:ho|abbiamo)\s+{_ADVERB}{_STEM}"
)
_PASSIVE = re.compile(rf"(?i)\b(?:è|sono)\s+{_ADVERB}stat[oaie]\s+{_ADVERB}{_STEM}")
# Stato risultante di una configurazione fatta "da Jarvis": "la sveglia è impostata",
# "le sette sono impostate", "il timer è attivo", "sarà attiva domani" (eval M1, T-300)
_CONFIG_STEMS = (
    "impostat",
    "programmat",
    "attivat",
    "disattivat",
    "salvat",
    "avviat",
    "fissat",
    "prenotat",
    "inviat",
    "spedit",
    "aggiunt",
    "creat",
    "registrat",
    "configurat",
    "pianificat",
    "annotat",
    "segnat",
    "inoltrat",
)
_STATE = re.compile(
    r"(?i)\b(?:è|sono|sarà|saranno)\s+(?:(?:ora|adesso|già|correttamente)\s+)?"
    r"(?:(?:" + "|".join(_CONFIG_STEMS) + r")[oaie]|attiv[oaie])\b"
)
_DONE = re.compile(r"(?i)^\W*fatt[oa]\s*(?:[!.,:;]|$)")  # "Fatto!", "Fatto, Signore."
# Passivo con agente o tempo = racconto di altri ("scritta da Dante", "aperto nel 1937")
_PASSIVE_CONTEXT = re.compile(
    r"(?i)^\W*\w*\s*(?:da|dal|dalla|dai|dagli|dalle|nel|nell'|negli|nei|nella|durante)\b|\b\d{3,4}\b"
)
_NEGATION = re.compile(r"(?i)\b(?:non|mai|né)\s+(?:\w+\s+){0,2}$")
# Ipotesi nella stessa proposizione: "se la sveglia è impostata", "quando l'avrò inviata"
_CONDITIONAL = re.compile(r"(?i)\b(?:se|qualora|quando|finché|nel caso)\b[^,.;:!?]*$")


def is_action_claim(sentence: str) -> bool:
    """True se la frase (anche incompleta) dichiara un'azione compiuta."""
    text = sentence.strip()
    if not text or text.endswith("?"):
        return False
    if _DONE.search(text):
        return True
    for match in _FIRST_PERSON.finditer(text):
        if not _hedged(text[: match.start()]):
            return True
    for match in [*_PASSIVE.finditer(text), *_STATE.finditer(text)]:
        if _hedged(text[: match.start()]) or _PASSIVE_CONTEXT.search(text[match.end() :]):
            continue
        return True
    return False


def _hedged(before: str) -> bool:
    """Negazione o ipotesi subito prima: "non ho impostato", "se è impostata"."""
    return bool(_NEGATION.search(before) or _CONDITIONAL.search(before))
