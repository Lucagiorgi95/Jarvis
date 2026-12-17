"""Suoni di sistema generati in codice (nessun asset esterno né protetto da copyright)."""

from __future__ import annotations

import numpy as np

from jarvis.core.contracts import AudioClip


def _tone(freq: float, ms: int, rate: int, volume: float) -> np.ndarray:
    t = np.arange(int(rate * ms / 1000)) / rate
    fade = np.minimum(1.0, np.minimum(t, t[::-1]) / 0.01)  # rampe da 10 ms: niente click
    return volume * np.sin(2 * np.pi * freq * t) * fade


def chime(sample_rate: int = 24_000, volume: float = 0.25) -> AudioClip:
    """Segnale di attivazione: due note ascendenti brevi (~150 ms)."""
    wave = np.concatenate(
        [
            _tone(880, 60, sample_rate, volume),
            np.zeros(sample_rate // 100),
            _tone(1320, 80, sample_rate, volume),
        ]
    )
    pcm = (wave * 32767).astype(np.int16).tobytes()
    return AudioClip(pcm=pcm, sample_rate=sample_rate)
