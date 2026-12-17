"""Sorgenti di frame alternative al microfono (file, test, benchmark)."""

from __future__ import annotations

import asyncio
import time
from collections.abc import AsyncIterator, Callable

import numpy as np

from jarvis.core.contracts import FRAME_SAMPLES, SAMPLE_RATE, AudioFrame


async def frames_from_pcm(
    pcm: np.ndarray,
    *,
    realtime: bool = True,
    tail_s: float = 0.0,
    clock: Callable[[], float] = time.monotonic,
) -> AsyncIterator[AudioFrame]:
    """PCM int16 16 kHz → frame da 80 ms; `realtime` li cadenza come un microfono vero.
    `tail_s` aggiunge silenzio in coda (per lasciare chiudere l'endpointing)."""
    audio = np.concatenate([pcm.astype(np.int16), np.zeros(int(tail_s * SAMPLE_RATE), np.int16)])
    step = FRAME_SAMPLES / SAMPLE_RATE
    start = clock()
    for n, i in enumerate(range(0, audio.size - FRAME_SAMPLES + 1, FRAME_SAMPLES)):
        if realtime:
            await asyncio.sleep(max(0.0, start + n * step - clock()))
        else:
            await asyncio.sleep(0)
        yield AudioFrame(pcm=audio[i : i + FRAME_SAMPLES].tobytes(), ts=clock())
