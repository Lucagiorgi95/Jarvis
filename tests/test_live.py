"""Sessione vocale composta con motori finti: nessun modello, microfono o server (T-207b)."""

from __future__ import annotations

import asyncio

import pytest

np = pytest.importorskip("numpy")

from jarvis.core.config import load  # noqa: E402
from jarvis.core.contracts import FRAME_SAMPLES, AudioClip  # noqa: E402
from jarvis.live import start_voice  # noqa: E402
from jarvis.voice.runtime import VoiceEngines  # noqa: E402
from jarvis.voice.sources import frames_from_pcm  # noqa: E402
from tests.voice.test_pipeline import FakeSTT, FakeTTS, MarkerVAD, MarkerWake  # noqa: E402


class CountingSink:
    def __init__(self) -> None:
        self.clips: list[AudioClip] = []

    def play(self, clip: AudioClip) -> None:
        self.clips.append(clip)

    def stop(self) -> None: ...

    async def wait_done(self) -> None:
        return None


def script(marks: str) -> np.ndarray:
    """Ogni carattere = un frame il cui primo byte è quel carattere (letto dai finti)."""
    return np.concatenate([np.full(FRAME_SAMPLES, ord(m), np.int16) for m in marks])


async def test_voice_session_answers_spoken_question() -> None:
    cfg = load()
    lines: list[str] = []
    sink = CountingSink()
    engines = VoiceEngines(MarkerWake(), MarkerVAD(), FakeSTT(), FakeTTS())  # type: ignore[arg-type]
    pcm = script(".W" + "...." + "S" * 6 + "." * 12)  # pausa: la finestra sorda dopo il chime
    app, voice = await start_voice(
        cfg,
        fake_llm=True,
        engines=engines,
        frames=frames_from_pcm(pcm, realtime=True),
        sink=sink,
        write=lines.append,
    )
    try:
        for _ in range(100):
            if any(line.startswith(f"{cfg.app.name} ›") for line in lines):
                break
            await asyncio.sleep(0.05)
    finally:
        await voice.aclose()
        await app.aclose()
    text = "".join(lines)
    assert "Lei › che ore sono" in text
    assert f"{cfg.app.name} ›" in text
    assert len(sink.clips) >= 2  # chime + almeno una proposizione sintetizzata
