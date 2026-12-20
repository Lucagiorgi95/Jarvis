"""I/O audio: microfono → `AudioFrame`, `AudioClip` → altoparlante, pre-roll.

I callback di PortAudio girano nel thread audio: copiano i byte e li passano all'event loop
con `call_soon_threadsafe`, senza log né allocazioni pesanti. Il backend (sounddevice) è
iniettabile: i test usano stream finti, nessun hardware.
"""

from __future__ import annotations

import asyncio
import math
import threading
import time
from collections import deque
from collections.abc import Callable
from typing import Any

import numpy as np
import structlog

from jarvis.core.contracts import FRAME_SAMPLES, SAMPLE_RATE, AudioClip, AudioFrame

log = structlog.get_logger(__name__)
StreamFactory = Callable[..., Any]  # firma compatibile con sd.InputStream / sd.OutputStream
Device = int | str | None
LEVEL_BLOCKS = 4  # un livello ogni 4 blocchi da 20 ms


def _sounddevice() -> Any:
    import sounddevice  # noqa: PLC0415  (extra voice: import solo quando serve)

    return sounddevice


def resample(pcm: bytes, src_rate: int, dst_rate: int) -> np.ndarray:
    """PCM int16 mono → array int16 a `dst_rate` (interpolazione lineare)."""
    data = np.frombuffer(pcm, dtype=np.int16)
    if src_rate == dst_rate or data.size == 0:
        return data.copy()
    n_out = round(data.size * dst_rate / src_rate)
    x_new = np.linspace(0, data.size - 1, n_out)
    return np.interp(x_new, np.arange(data.size), data).astype(np.int16)


def pcm_level(data: np.ndarray) -> float:
    """Intensità percepita 0–1 di campioni int16 (−55 dB → 0, −10 dB → 1), per l'HUD."""
    if data.size == 0:
        return 0.0
    rms = float(np.sqrt(np.mean(np.square(data.astype(np.float32)))))
    db = 20 * math.log10(max(rms, 1.0) / 32768)
    return min(1.0, max(0.0, (db + 55) / 45))


class PreRoll:
    """Ultimi N secondi di frame: l'inizio della frase non va perso dopo la wake word."""

    def __init__(self, seconds: float = 1.5) -> None:
        self._frames: deque[AudioFrame] = deque(
            maxlen=max(1, math.ceil(seconds * SAMPLE_RATE / FRAME_SAMPLES))
        )

    def push(self, frame: AudioFrame) -> None:
        self._frames.append(frame)

    def snapshot(self) -> list[AudioFrame]:
        return list(self._frames)

    def clear(self) -> None:
        self._frames.clear()


class MicStream:
    """Microfono 16 kHz mono int16 in frame da FRAME_SAMPLES; `async for frame in mic`."""

    def __init__(
        self,
        *,
        device: Device = None,
        queue_size: int = 64,
        stream_factory: StreamFactory | None = None,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._device = device
        self._factory = stream_factory
        self._clock = clock
        self._queue: asyncio.Queue[AudioFrame] = asyncio.Queue(queue_size)
        self._stream: Any = None
        self._loop: asyncio.AbstractEventLoop | None = None
        self.dropped = 0  # frame scartati perché nessuno li consumava
        self.overflows = 0  # segnalati da PortAudio

    async def start(self) -> None:
        self._loop = asyncio.get_running_loop()
        factory = self._factory or _sounddevice().InputStream
        self._stream = factory(
            samplerate=SAMPLE_RATE,
            blocksize=FRAME_SAMPLES,
            channels=1,
            dtype="int16",
            device=self._device,
            latency="low",
            callback=self._callback,
        )
        self._stream.start()
        log.info("mic_started", device=self._device)

    async def stop(self) -> None:
        if self._stream is not None:
            self._stream.stop()
            self._stream.close()
            self._stream = None
            log.info("mic_stopped", dropped=self.dropped, overflows=self.overflows)

    def _callback(self, indata: Any, frames: int, time_info: Any, status: Any) -> None:
        if status:
            self.overflows += 1
        pcm = bytes(indata[:, 0].tobytes()) if getattr(indata, "ndim", 1) == 2 else bytes(indata)
        if self._loop is not None:
            self._loop.call_soon_threadsafe(self._put, pcm, self._clock())

    def _put(self, pcm: bytes, ts: float) -> None:
        if self._queue.full():
            self._queue.get_nowait()
            self.dropped += 1
        self._queue.put_nowait(AudioFrame(pcm=pcm, ts=ts))

    async def read(self) -> AudioFrame:
        return await self._queue.get()

    def __aiter__(self) -> MicStream:
        return self

    async def __anext__(self) -> AudioFrame:
        return await self.read()


class Speaker:
    """Riproduce clip in coda; `stop()` interrompe entro un blocco (20 ms)."""

    def __init__(
        self,
        *,
        device: Device = None,
        sample_rate: int = 24_000,
        block_ms: int = 20,
        stream_factory: StreamFactory | None = None,
        on_start: Callable[[], None] | None = None,
        on_finish: Callable[[], None] | None = None,
        on_level: Callable[[float], None] | None = None,
    ) -> None:
        self._device = device
        self.sample_rate = sample_rate
        self._block = sample_rate * block_ms // 1000
        self._factory = stream_factory
        self._on_start = on_start
        self._on_finish = on_finish
        self._on_level = on_level
        self._blocks = 0
        self._lock = threading.Lock()
        self._pending: deque[np.ndarray] = deque()
        self._playing = False
        self._idle = asyncio.Event()
        self._idle.set()
        self._stream: Any = None
        self._loop: asyncio.AbstractEventLoop | None = None

    @property
    def playing(self) -> bool:
        return self._playing

    async def start(self) -> None:
        self._loop = asyncio.get_running_loop()
        factory = self._factory or _sounddevice().OutputStream
        self._stream = factory(
            samplerate=self.sample_rate,
            blocksize=self._block,
            channels=1,
            dtype="int16",
            device=self._device,
            latency="low",
            callback=self._callback,
        )
        self._stream.start()

    async def aclose(self) -> None:
        self.stop()
        if self._stream is not None:
            self._stream.stop()
            self._stream.close()
            self._stream = None

    def play(self, clip: AudioClip) -> None:
        data = resample(clip.pcm, clip.sample_rate, self.sample_rate)
        with self._lock:
            self._pending.append(data)
        self._idle.clear()

    def stop(self) -> None:
        """Svuota la coda: il prossimo blocco è silenzio."""
        with self._lock:
            self._pending.clear()
            was_playing, self._playing = self._playing, False
        if was_playing:
            self._notify(self._finished)
        else:
            self._idle.set()

    async def wait_done(self) -> None:
        await self._idle.wait()

    def _callback(self, outdata: Any, frames: int, time_info: Any, status: Any) -> None:
        out = np.zeros(frames, dtype=np.int16)
        filled = 0
        with self._lock:
            while filled < frames and self._pending:
                head = self._pending[0]
                take = min(frames - filled, head.size)
                out[filled : filled + take] = head[:take]
                filled += take
                if take == head.size:
                    self._pending.popleft()
                else:
                    self._pending[0] = head[take:]
            started = filled > 0 and not self._playing
            finished = self._playing and not self._pending and filled < frames
            self._playing = (self._playing or started) and not finished
        outdata[:, 0] = out
        self._blocks += 1
        if self._on_level is not None and (
            finished or (filled and self._blocks % LEVEL_BLOCKS == 0)
        ):
            report, level = self._on_level, 0.0 if finished else pcm_level(out)
            self._notify(lambda: report(level))
        if started:
            self._notify(self._started)
        if finished:
            self._notify(self._finished)

    def _notify(self, fn: Callable[[], None]) -> None:
        if self._loop is not None:
            self._loop.call_soon_threadsafe(fn)

    def _started(self) -> None:
        if self._on_start is not None:
            self._on_start()

    def _finished(self) -> None:
        if not self._pending:
            self._idle.set()
        if self._on_finish is not None:
            self._on_finish()
