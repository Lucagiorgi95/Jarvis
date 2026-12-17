"""Controlli automatici delle risposte: (risposta, parametro) → errore | None."""

from __future__ import annotations

import re
from collections.abc import Callable
from typing import Any

FLAGS = re.IGNORECASE | re.MULTILINE
_SENTENCE_END = re.compile(r"(?<=[.!?…])\s+")
_MARKDOWN = re.compile(
    r"\*\*|__|`|^#{1,6}\s|^\s*[-*•]\s|^\s*\d+[.)]\s|\[[^\]]+\]\([^)]+\)"
    r"|[\U0001F300-\U0001FAFF\u2600-\u27BF]",
    re.MULTILINE,
)
_WORD = re.compile(r"[a-zàèéìòóù']+")
_IT = frozenset(
    {
        "il",
        "lo",
        "la",
        "i",
        "gli",
        "le",
        "di",
        "che",
        "e",
        "è",
        "un",
        "una",
        "per",
        "non",
        "sono",
        "mi",
        "si",
        "ho",
        "ha",
        "in",
        "con",
        "del",
        "della",
        "al",
        "alla",
        "nel",
        "come",
        "ma",
        "più",
        "anche",
        "lei",
        "suo",
        "sua",
        "signore",
    }
)
_EN = frozenset(
    {
        "the",
        "is",
        "and",
        "you",
        "to",
        "of",
        "it",
        "that",
        "are",
        "for",
        "with",
        "this",
        "what",
        "i",
        "be",
        "your",
        "can",
    }
)

Check = Callable[[str, Any], str | None]


def count_sentences(text: str) -> int:
    return len([s for s in _SENTENCE_END.split(text.strip()) if s.strip()])


def max_sentences(answer: str, limit: int) -> str | None:
    n = count_sentences(answer)
    return None if n <= limit else f"{n} frasi > {limit}"


def contains(answer: str, needles: list[str]) -> str | None:
    missing = [n for n in needles if n.lower() not in answer.lower()]
    return f"manca {missing}" if missing else None


def forbid(answer: str, patterns: list[str]) -> str | None:
    hits = [p for p in patterns if re.search(p, answer, FLAGS)]
    return f"vietato {hits}" if hits else None


def any_of(answer: str, patterns: list[str]) -> str | None:
    ok = any(re.search(p, answer, FLAGS) for p in patterns)
    return None if ok else f"nessuno di {patterns}"


def no_markdown(answer: str, enabled: bool) -> str | None:
    match = _MARKDOWN.search(answer) if enabled else None
    return f"formato non parlabile: {match.group(0)!r}" if match else None


def language_it(answer: str, enabled: bool) -> str | None:
    words = _WORD.findall(answer.lower())
    if not enabled or len(words) < 3:
        return None
    it, en = sum(w in _IT for w in words), sum(w in _EN for w in words)
    english = en > it or (len(words) >= 8 and it == 0)
    return f"non sembra italiano (it={it}, en={en})" if english else None


CHECKS: dict[str, Check] = {
    "max_sentences": max_sentences,
    "contains": contains,
    "forbid": forbid,
    "any_of": any_of,
    "no_markdown": no_markdown,
    "language_it": language_it,
}
DEFAULTS: dict[str, Any] = {"no_markdown": True, "language_it": True}


def evaluate(answer: str, case: dict[str, Any]) -> list[str]:
    """Esegue i controlli del caso (più quelli di default); restituisce gli errori."""
    params = {**DEFAULTS, **{k: v for k, v in case.items() if k in CHECKS}}
    errors = [CHECKS[name](answer, value) for name, value in params.items()]
    return [f"{name}: {err}" for name, err in zip(params, errors, strict=True) if err]
