"""Pocket TTS: streaming, interruzione ed errori con un modello finto; voce reale (slow)."""

from __future__ import annotations

import asyncio
import threading
import time
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

import pytest

np = pytest.importorskip("numpy")

from jarvis.core.errors import ConfigError, ExternalServiceError  # noqa: E402
from jarvis.voice.clauses import ClauseSplitter  # noqa: E402
from jarvis.voice.pocket import LEAD_FRAMES, PocketTTS  # noqa: E402


class Frame:
    def numpy(self) -> Any:
        return np.full((1, 10), 0.5, np.float32)


class FakeModel:
    sample_rate = 24_000

    def __init__(self, frames: int, fail: bool = False) -> None:
        self.frames, self.fail, self.made = frames, fail, 0

    def generate_audio_stream(
        self, state: Any, text: str, *, stop: threading.Event
    ) -> Iterator[Frame]:
        for _ in range(self.frames):
            if stop.is_set():
                return
            self.made += 1
            time.sleep(0.005)
            yield Frame()
        if self.fail:
            raise RuntimeError("esploso")


def engine(model: FakeModel) -> PocketTTS:
    tts = PocketTTS.__new__(PocketTTS)
    tts._model, tts._voices = model, {"v": object()}
    tts._executor = ThreadPoolExecutor(max_workers=1)
    return tts


@pytest.mark.parametrize("frames", [1, LEAD_FRAMES, 8])
async def test_streams_every_frame_after_a_short_lead(frames: int) -> None:
    tts = engine(FakeModel(frames))
    clips = [c async for c in tts.synthesize("ciao", voice="v")]
    assert sum(len(c.pcm) for c in clips) == frames * 20
    assert len(clips) == max(1, frames - LEAD_FRAMES + 1)
    tts.close()


async def test_cancelling_the_listener_stops_the_synthesis() -> None:
    model = FakeModel(400)
    tts = engine(model)
    started = asyncio.Event()

    async def listen() -> None:
        async for _ in tts.synthesize("lunghissimo", voice="v"):
            started.set()

    task = asyncio.create_task(listen())
    await started.wait()
    task.cancel()
    await asyncio.gather(task, return_exceptions=True)
    await asyncio.sleep(0.05)
    made = model.made
    await asyncio.sleep(0.05)
    assert model.made == made < 400
    tts.close()


async def test_model_errors_reach_the_listener() -> None:
    tts = engine(FakeModel(1, fail=True))
    with pytest.raises(ExternalServiceError, match="esploso"):
        _ = [c async for c in tts.synthesize("ciao", voice="v")]
    tts.close()


def test_missing_files_say_what_to_run(tmp_path: Path) -> None:
    with pytest.raises(ConfigError, match="setup_models"):
        PocketTTS(tmp_path)


def test_whole_sentences_are_not_cut_at_the_first_comma() -> None:
    splitter = ClauseSplitter.whole_sentences()
    text = "Domani a Milano pioverà nel pomeriggio, quindi prenda l'ombrello. Serve "
    assert splitter.feed(text) == [
        "Domani a Milano pioverà nel pomeriggio, quindi prenda l'ombrello."
    ]


MODELS = Path("models/pocket")


@pytest.mark.slow
@pytest.mark.skipif(not (MODELS / "model.safetensors").exists(), reason="scripts/setup_models.py")
async def test_real_voice_starts_quickly_and_offline(monkeypatch: pytest.MonkeyPatch) -> None:
    import socket  # noqa: PLC0415

    def no_network(*_: Any, **__: Any) -> None:
        raise AssertionError("accesso alla rete")

    monkeypatch.setattr(socket, "getaddrinfo", no_network)
    tts = PocketTTS(MODELS)
    tts.warm_up("giovanni")
    start, first, audio = time.perf_counter(), 0.0, 0.0
    async for clip in tts.synthesize("Buongiorno, Signore. Sono le nove.", voice="giovanni"):
        first = first or time.perf_counter() - start
        audio += clip.duration_s
    tts.close()
    print(f"primo audio {first:.2f} s, durata {audio:.1f} s")
    assert first <= 0.8
    assert 1.5 < audio < 6
