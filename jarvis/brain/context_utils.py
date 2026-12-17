"""Utilità del ContextManager: data in italiano, troncamento, stima dei messaggi."""

from __future__ import annotations

import json
from collections.abc import Callable, Sequence
from datetime import datetime

from jarvis.core.contracts import ChatMessage, ToolSpec

MESSAGE_OVERHEAD_TOKENS = 4  # ruolo e delimitatori del template di chat
_DAYS = ("lunedì", "martedì", "mercoledì", "giovedì", "venerdì", "sabato", "domenica")
_MONTHS = (
    "gennaio",
    "febbraio",
    "marzo",
    "aprile",
    "maggio",
    "giugno",
    "luglio",
    "agosto",
    "settembre",
    "ottobre",
    "novembre",
    "dicembre",
)

Counter = Callable[[str], int]


def italian_now(now: datetime) -> str:
    """Es.: 'mercoledì 17 dicembre 2026, 14:40' (indipendente dal locale di sistema)."""
    day = _DAYS[now.weekday()]
    return f"{day} {now.day} {_MONTHS[now.month - 1]} {now.year}, {now:%H:%M}"


def truncate_middle(text: str, max_tokens: int, count: Counter) -> str:
    """Tiene inizio e fine del testo con una nota sui token omessi."""
    total = count(text)
    if total <= max_tokens:
        return text
    keep_chars = max(0, int(len(text) * (max_tokens - 12) / total))
    head, tail = text[: keep_chars // 2], text[len(text) - keep_chars // 2 :]
    omitted = total - count(head) - count(tail)
    return f"{head}\n[… {omitted} token omessi …]\n{tail}"


def message_tokens(msg: ChatMessage, count: Counter) -> int:
    return count(msg.content) + MESSAGE_OVERHEAD_TOKENS


def messages_tokens(msgs: Sequence[ChatMessage], count: Counter) -> int:
    return sum(message_tokens(m, count) for m in msgs)


def tools_tokens(tools: Sequence[ToolSpec], count: Counter) -> int:
    payload = [t.model_dump(include={"name", "description", "parameters"}) for t in tools]
    return count(json.dumps(payload, ensure_ascii=False)) if tools else 0
