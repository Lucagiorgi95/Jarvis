"""Utilità audio per gli spike voce: lettura WAV a 16 kHz mono int16, normalizzazione testo."""

from __future__ import annotations

import re
from math import gcd
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.signal import resample_poly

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
_TENS = [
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
]


def number_to_words(n: int) -> str:
    """Numeri italiani 0–999 in lettere (abbastanza per normalizzare le trascrizioni)."""
    if n < 20:
        return _UNITS[n]
    if n < 100:
        tens, unit = divmod(n, 10)
        word = _TENS[tens]
        if unit in (1, 8):
            word = word[:-1]
        return word + (_UNITS[unit] if unit else "")
    hundreds, rest = divmod(n, 100)
    head = "cento" if hundreds == 1 else _UNITS[hundreds] + "cento"
    return head + (number_to_words(rest) if rest else "")


def normalize(text: str) -> str:
    """Minuscole, niente punteggiatura, numeri e orari in lettere."""
    text = text.lower().replace("’", "'")
    text = re.sub(r"(\d{1,2}):(\d{2})", lambda m: f"{m[1]} e {m[2]}", text)
    text = re.sub(r"\d+", lambda m: number_to_words(int(m[0])) if int(m[0]) < 1000 else m[0], text)
    text = re.sub(r"[^\w' ]+", " ", text).replace("'", " ")
    return " ".join(text.split())


def load_16k(path: Path) -> np.ndarray:
    """WAV qualsiasi → int16 mono 16 kHz."""
    data, rate = sf.read(str(path), dtype="float32", always_2d=True)
    mono = data.mean(axis=1)
    if rate != 16000:
        g = gcd(16000, rate)
        mono = resample_poly(mono, 16000 // g, rate // g)
    return (np.clip(mono, -1, 1) * 32767).astype(np.int16)
