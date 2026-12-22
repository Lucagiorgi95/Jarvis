"""Elenco delle capacità reali per la persona (ADR-010): deriva dagli strumenti attivi.

La risposta parlata non riceve gli strumenti (T-307): senza questo elenco il modello non sa
cosa può fare e promette azioni impossibili. È fisso per tutta la sessione (cache KV).
"""

from __future__ import annotations

import re
from collections.abc import Sequence

from jarvis.core.contracts import ToolSpec

NO_WEB = "ricerche su internet, prezzi o notizie in tempo reale, "
WEB_RULE = (
    ". Prezzi, notizie, meteo, risultati e altri dati di oggi li sai solo se in fondo alla "
    "conversazione c'è il risultato di una ricerca; se non c'è, rispondi «Non lo so»"
)
NO_TOOLS = "nessuna, puoi solo conversare"
_DETAIL = re.compile(r"[:;(.,]")  # la prima proposizione basta: il resto serve al router


def describe_capabilities(tools: Sequence[ToolSpec]) -> str:
    """Es.: "avvia un timer o conto alla rovescia di N minuti o secondi; elenca i timer…"."""
    items = [_DETAIL.split(t.description, maxsplit=1)[0].strip() for t in tools]
    text = "; ".join(i[:1].lower() + i[1:] for i in items if i) or NO_TOOLS
    return text if web_limits(tools) else text + WEB_RULE


def web_limits(tools: Sequence[ToolSpec]) -> str:
    """Le ricerche stanno tra le cose impossibili solo se manca lo strumento (T-503)."""
    return "" if any(t.name == "web_search" for t in tools) else NO_WEB
