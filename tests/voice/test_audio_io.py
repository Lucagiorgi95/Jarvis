"""Audio I/O con stream finti, nessun hardware (T-201)."""

from __future__ import annotations

import asyncio
import threading
import time
from typing import Any, ClassVar

import pytest

np = pytest.importorskip("numpy")

from jarvis.core.contracts import FRAME_SAMPLES, AudioClip, AudioFrame  # noqa: E402
from jarvis.voice.audio_io import MicStream, PreRoll, Speaker, resample  # noqa: E402


class FakeStream:
    """Imita sd.InputStream/OutputStream: conserva il callback, start/stop/close."""

    instances: ClassVar[list[FakeStream]] = []

    def __init__(self, **kwargs: Any) -> None:
        self.kwargs = kwargs
        self.callback = kwargs["callback"]
        self.started = self.closed = False
        FakeStream.instances.append(self)

    def start(self) -> None:
        self.started = True

    def stop(self) -> None:
        self.started = False

    def close(self) -> None:
        self.closed = True


def block(value: int, n: int = FRAME_SAMPLES) -> Any:
    return np.full((n, 1), value, dtype=np.int16)


async def test_mic_frames_in_order_from_audio_thread() -> None:
    mic = MicStream(stream_factory=FakeStream)
    await mic.start()
    stream = FakeStream.instances[-1]
    assert stream.kwargs["samplerate"] == 16_000
    assert stream.kwargs["blocksize"] == FRAME_SAMPLES

    def audio_thread() -> None:
        for i in range(5):
            stream.callback(block(i), FRAME_SAMPLES, None, None)

    t = threading.Thread(target=audio_thread)
    t.start()
    t.join()
    frames = [await asyncio.wait_for(mic.read(), 1) for _ in range(5)]
    assert [np.frombuffer(f.pcm, np.int16)[0] for f in frames] == [0, 1, 2, 3, 4]
    assert all(len(f.pcm) == FRAME_SAMPLES * 2 for f in frames)
    await mic.stop()
    assert stream.closed


async def test_mic_full_queue_drops_oldest() -> None:
    mic = MicStream(stream_factory=FakeStream, queue_size=3)
    await mic.start()
    stream = FakeStream.instances[-1]
    for i in range(5):
        stream.callback(block(i), FRAME_SAMPLES, None, "input overflow" if i == 0 else None)
    await asyncio.sleep(0.01)
    first = await mic.read()
    assert np.frombuffer(first.pcm, np.int16)[0] == 2
    assert mic.dropped == 2
    assert mic.overflows == 1


def test_preroll_keeps_last_seconds() -> None:
    pre = PreRoll(seconds=0.24)  # 3 frame da 80 ms
    for i in range(10):
        pre.push(AudioFrame(pcm=b"\x00\x00", ts=float(i)))
    assert [f.ts for f in pre.snapshot()] == [7.0, 8.0, 9.0]
    pre.clear()
    assert pre.snapshot() == []


def test_resample_lengths() -> None:
    pcm = np.arange(1600, dtype=np.int16).tobytes()
    assert resample(pcm, 16_000, 24_000).size == 2400
    assert resample(pcm, 16_000, 16_000).size == 1600


async def speaker_with_events() -> tuple[Speaker, FakeStream, list[str]]:
    events: list[str] = []
    spk = Speaker(
        sample_rate=16_000,
        stream_factory=FakeStream,
        on_start=lambda: events.append("start"),
        on_finish=lambda: events.append("finish"),
    )
    await spk.start()
    return spk, FakeStream.instances[-1], events


def pull(stream: FakeStream, frames: int = 320) -> Any:
    out = np.zeros((frames, 1), dtype=np.int16)
    stream.callback(out, frames, None, None)
    return out[:, 0]


async def test_speaker_plays_clips_in_order_then_finishes() -> None:
    spk, stream, events = await speaker_with_events()
    spk.play(AudioClip(pcm=np.full(400, 7, np.int16).tobytes()))
    spk.play(AudioClip(pcm=np.full(400, 9, np.int16).tobytes()))
    first, second, third = pull(stream), pull(stream), pull(stream)
    assert (first == 7).all()
    assert list(second[:80]) == [7] * 80
    assert list(second[80:]) == [9] * 240
    assert (third[:160] == 9).all()
    assert (third[160:] == 0).all()
    await asyncio.sleep(0.01)
    assert events == ["start", "finish"]
    await asyncio.wait_for(spk.wait_done(), 1)
    await spk.aclose()


async def test_speaker_stop_is_silence_on_next_block() -> None:
    spk, stream, events = await speaker_with_events()
    spk.play(AudioClip(pcm=np.full(16_000, 5, np.int16).tobytes()))
    assert (pull(stream) == 5).all()
    t0 = time.perf_counter()
    spk.stop()
    assert (pull(stream) == 0).all()  # il blocco successivo (20 ms) è già silenzio
    assert time.perf_counter() - t0 < 0.05
    await asyncio.sleep(0.01)
    assert events == ["start", "finish"]
    assert not spk.playing
    await spk.aclose()


@pytest.mark.audio
async def test_real_microphone_and_speaker() -> None:
    """Manuale: 1 s di microfono (solo conteggio, nulla salvato) e 0,3 s di silenzio in uscita."""
    mic = MicStream()
    await mic.start()
    cpu0, t0 = time.process_time(), time.monotonic()
    frames = [await asyncio.wait_for(mic.read(), 2) for _ in range(12)]
    cpu = (time.process_time() - cpu0) / (time.monotonic() - t0)
    await mic.stop()
    assert len(frames) == 12
    print(f"CPU con microfono aperto: {cpu:.1%} di un core")
    spk = Speaker()
    await spk.start()
    spk.play(AudioClip(pcm=bytes(2 * 4800), sample_rate=16_000))
    await asyncio.wait_for(spk.wait_done(), 3)
    await spk.aclose()


async def test_speaker_reports_levels_while_playing_and_zero_at_the_end() -> None:
    levels: list[float] = []
    spk = Speaker(sample_rate=16_000, stream_factory=FakeStream, on_level=levels.append)
    await spk.start()
    stream = FakeStream.instances[-1]
    spk.play(AudioClip(pcm=np.full(320 * 8, 8000, np.int16).tobytes()))
    for _ in range(9):
        pull(stream)
    await asyncio.sleep(0.01)
    assert len(levels) == 3 and levels[0] > 0.5 and levels[-1] == 0.0
    await spk.aclose()
