"""Numeri interi in lettere, in italiano (0 – 999.999.999.999)."""

from __future__ import annotations

_UNITS = [
    "zero",
    "uno",
    "due",
    "tre",
    "quattro",
    "cinque",
    "sei",
    "sette",
    "otto",
    "nove",
    "dieci",
    "undici",
    "dodici",
    "tredici",
    "quattordici",
    "quindici",
    "sedici",
    "diciassette",
    "diciotto",
    "diciannove",
]
_TENS = (
    "",
    "",
    "venti",
    "trenta",
    "quaranta",
    "cinquanta",
    "sessanta",
    "settanta",
    "ottanta",
    "novanta",
)
_BIG = ((1_000_000_000, "un miliardo", "miliardi"), (1_000_000, "un milione", "milioni"))


def _below_thousand(n: int) -> str:
    if n < 20:
        return _UNITS[n]
    if n < 100:
        tens, unit = divmod(n, 10)
        word = _TENS[tens]
        if unit in (1, 8):  # ventuno, ventotto: cade la vocale
            word = word[:-1]
        return word + (_UNITS[unit] if unit else "")
    hundreds, rest = divmod(n, 100)
    head = "cento" if hundreds == 1 else _UNITS[hundreds] + "cento"
    if rest == 8 or 80 <= rest <= 89:  # centotto, centottanta
        head = head[:-1]
    return head + (_below_thousand(rest) if rest else "")


def _compose(n: int) -> str:
    for size, one, many in _BIG:
        if n >= size:
            count, rest = divmod(n, size)
            head = one if count == 1 else f"{_compose(count)} {many}"
            return head + (f" {_compose(rest)}" if rest else "")
    if n >= 1000:
        thousands, rest = divmod(n, 1000)
        head = "mille" if thousands == 1 else _below_thousand(thousands) + "mila"
        return head + (_below_thousand(rest) if rest else "")
    return _below_thousand(n)


def number_to_words(n: int) -> str:
    """Es. 23 → "ventitré", 108 → "centotto", 2026 → "duemilaventisei"."""
    if n < 0:
        return "meno " + number_to_words(-n)
    words = _compose(n)
    if n > 20 and n % 10 == 3 and words.endswith("tre"):
        words = words[:-3] + "tré"
    return words
