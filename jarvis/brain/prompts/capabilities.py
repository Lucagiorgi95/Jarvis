"""Elenco delle capacità reali per la persona (ADR-010): deriva dagli strumenti attivi.

La risposta parlata non riceve gli strumenti (T-307): senza questo elenco il modello non sa
cosa può fare e promette azioni impossibili. È fisso per tutta la sessione (cache KV).
"""

from __future__ import annotations

import re
from collections.abc import Sequence

from jarvis.core.contracts import ToolSpec

NO_TOOLS = "nessuna, puoi solo conversare"
_DETAIL = re.compile(r"[:;(.,]")  # la prima proposizione basta: il resto serve al router


def describe_capabilities(tools: Sequence[ToolSpec]) -> str:
    """Es.: "avvia un timer o conto alla rovescia di N minuti o secondi; elenca i timer…"."""
    items = [_DETAIL.split(t.description, maxsplit=1)[0].strip() for t in tools]
    return "; ".join(i[:1].lower() + i[1:] for i in items if i) or NO_TOOLS
