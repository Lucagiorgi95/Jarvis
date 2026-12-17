"""Normalizzazione del testo per il TTS (FR-VOC-008, ADR-007).

L'LLM scrive cifre, orari, importi e sigle; qui diventano parole italiane in modo
deterministico. Funzione pura: nessuno stato, nessun I/O.
"""

from __future__ import annotations

import re
from collections.abc import Callable

from jarvis.voice.numbers_it import number_to_words

_MONTHS = [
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
]
_ORDINALS_M = [
    "primo",
    "secondo",
    "terzo",
    "quarto",
    "quinto",
    "sesto",
    "settimo",
    "ottavo",
    "nono",
    "decimo",
]
_UNITS = {  # (singolare, plurale) — solo dopo un numero
    "km/h": ("chilometro orario", "chilometri orari"),
    "km": ("chilometro", "chilometri"),
    "kg": ("chilo", "chili"),
    "cm": ("centimetro", "centimetri"),
    "mm": ("millimetro", "millimetri"),
    "ml": ("millilitro", "millilitri"),
    "kWh": ("chilowattora", "chilowattora"),
    "GB": ("gigabyte", "gigabyte"),
    "MB": ("megabyte", "megabyte"),
    "°C": ("grado", "gradi"),
    "°": ("grado", "gradi"),
    "min": ("minuto", "minuti"),
    "m": ("metro", "metri"),
    "g": ("grammo", "grammi"),
    "l": ("litro", "litri"),
    "h": ("ora", "ore"),
    "W": ("watt", "watt"),
}
_ACRONYMS = {
    "USB": "u esse bi",
    "PC": "pi ci",
    "TV": "ti vu",
    "IA": "i a",
    "AI": "a i",
    "PDF": "pi di effe",
    "WiFi": "uai fai",
    "Wi-Fi": "uai fai",
    "OK": "okay",
    "SMS": "esse emme esse",
    "GPS": "gi pi esse",
    "CPU": "ci pi u",
    "GPU": "gi pi u",
    "URL": "u erre elle",
    "HTML": "acca ti emme elle",
    "IP": "i pi",
}
_NUM = r"\d{1,3}(?:\.\d{3})+|\d+"  # 3.500 = tremilacinquecento (separatore italiano)
_DEC = rf"(?:{_NUM})(?:,\d+)?"


def _int(text: str) -> int:
    return int(text.replace(".", ""))


def _cardinal(text: str, *, apocope: bool = False) -> str:
    n = _int(text)
    return "un" if apocope and n == 1 else number_to_words(n)


def _decimal(text: str) -> str:
    whole, _, frac = text.partition(",")
    words = _cardinal(whole)
    if frac:
        words += " virgola " + (
            number_to_words(int(frac))
            if not frac.startswith("0")
            else " ".join(number_to_words(int(d)) for d in frac)
        )
    return words


def _money(amount: str, currency: str) -> str:
    whole, _, cents = amount.partition(",")
    singular = _int(whole) == 1
    name = {
        "€": "euro",
        "$": "dollar" + ("o" if singular else "i"),
        "£": "sterlin" + ("a" if singular else "e"),
    }[currency]
    words = f"{_cardinal(whole, apocope=True)} {name}"
    if cents and int(cents):
        words += f" e {number_to_words(int(cents.ljust(2, '0')[:2]))}"
    return words


def _time(m: re.Match[str]) -> str:
    hours, minutes = int(m["h"]), int(m["m"])
    words = number_to_words(hours)
    return words if minutes == 0 else f"{words} e {number_to_words(minutes)}"


def _date(m: re.Match[str]) -> str:
    day, month = int(m["d"]), int(m["mo"])
    if not (1 <= day <= 31 and 1 <= month <= 12):
        return m[0]
    words = ("primo" if day == 1 else number_to_words(day)) + " " + _MONTHS[month - 1]
    return words + (f" {number_to_words(_year(m['y']))}" if m["y"] else "")


def _year(text: str) -> int:
    year = int(text)
    return year + 2000 if year < 100 else year


def _unit(m: re.Match[str]) -> str:
    singular, plural = _UNITS[m["u"]]
    one = _int(m["n"].partition(",")[0]) == 1 and "," not in m["n"]
    return f"{'un' if one else _decimal(m['n'])} {singular if one else plural}"


def _ordinal(m: re.Match[str]) -> str:
    n = int(m["n"])
    if not 1 <= n <= len(_ORDINALS_M):
        return number_to_words(n)
    word = _ORDINALS_M[n - 1]
    return word[:-1] + "a" if m["g"] == "ª" else word


_UNIT_ALT = "|".join(re.escape(u) for u in sorted(_UNITS, key=len, reverse=True))
_RULES: list[tuple[re.Pattern[str], str | Callable[[re.Match[str]], str]]] = [
    (re.compile(r"\[([^\]]+)\]\([^)]+\)"), r"\1"),  # link markdown → testo
    (re.compile(r"(?:https?://|www\.)[^\s]*[^\s.,;:!?)]"), ""),  # niente URL nel parlato
    (re.compile(r"\*\*|__|`+|^#{1,6}\s*|^\s*[-*•]\s+", re.MULTILINE), ""),
    (re.compile(r"[\U0001F300-\U0001FAFF\u2600-\u27BF\uFE0F]"), ""),
    (re.compile(r"\b(?P<d>\d{1,2})/(?P<mo>\d{1,2})(?:/(?P<y>\d{2,4}))?\b"), _date),
    (re.compile(r"\b(?P<h>[01]?\d|2[0-3])[:.](?P<m>[0-5]\d)\b(?!\s*(?:%|€|,\d))"), _time),
    (re.compile(rf"(?P<c>[€$£])\s?(?P<a>{_DEC})"), lambda m: _money(m["a"], m["c"])),
    (re.compile(rf"(?P<a>{_DEC})\s?(?P<c>[€$£])"), lambda m: _money(m["a"], m["c"])),
    (re.compile(rf"(?P<a>{_DEC})\s?euro\b"), lambda m: _money(m["a"], "€")),
    (re.compile(rf"(?P<a>{_DEC})\s?%"), lambda m: _decimal(m["a"]) + " per cento"),
    (re.compile(r"\b(?P<n>\d{1,2})(?P<g>[°ºª])(?!C)"), _ordinal),
    (re.compile(rf"(?P<n>{_DEC})\s?(?P<u>{_UNIT_ALT})(?![\w/])"), _unit),
    (re.compile(r"(?<=\d)\s?[x×]\s?(?=\d)"), " per "),
    (re.compile(r"(?<=\d)\s?\+\s?(?=\d)"), " più "),
    (re.compile(r"(?<=\d)\s?=\s?(?=\d)"), " uguale "),
    (re.compile(r"(?<![\w,.])-(?=\d)"), "meno "),
    (re.compile(rf"\b{_DEC}\b"), lambda m: _decimal(m[0])),
    (
        re.compile(r"\b(" + "|".join(re.escape(a) for a in _ACRONYMS) + r")\b"),
        lambda m: _ACRONYMS[m[0]],
    ),
    (re.compile(r"\s*&\s*"), " e "),
    (re.compile(r"[ \t]{2,}"), " "),
    (re.compile(r"[ \t]+(?=[,.;:!?])"), ""),
]


def normalize_it(text: str) -> str:
    """Testo scritto → testo da leggere ad alta voce, in italiano."""
    for pattern, repl in _RULES:
        text = pattern.sub(repl, text)
    return text.strip()
