"""Wake word: soglia, cooldown, reset; modello reale sui WAV sintetici (T-202)."""

from __future__ import annotations

import asyncio
from pathlib import Path

import pytest

np = pytest.importorskip("numpy")

from bench.audio_utils import load_16k  # noqa: E402
from jarvis.core.bus import EventBus  # noqa: E402
from jarvis.core.contracts import FRAME_SAMPLES, AudioFrame  # noqa: E402
from jarvis.core.events import Event, WakeWordDetected  # noqa: E402
from jarvis.voice.sounds import chime  # noqa: E402
from jarvis.voice.wake import OpenWakeWordDetector, WakeLoop  # noqa: E402

SILENCE = bytes(FRAME_SAMPLES * 2)


class ScriptedDetector:
    def __init__(self, scores: list[float]) -> None:
        self.scores = scores
        self.resets = 0

    def score(self, frame: AudioFrame) -> float:
        return self.scores.pop(0) if self.scores else 0.0

    def reset(self) -> None:
        self.resets += 1


async def run_frames(
    scores: list[float], *, threshold: float = 0.4, cooldown_s: float = 2.0
) -> tuple[list[int], ScriptedDetector, list[Event]]:
    bus = EventBus()
    seen: list[Event] = []

    async def record(ev: Event) -> None:
        seen.append(ev)

    bus.subscribe(WakeWordDetected, record)
    det = ScriptedDetector(list(scores))
    loop = WakeLoop(det, bus, threshold=threshold, cooldown_s=cooldown_s)
    hits = [i for i in range(len(scores)) if await loop.feed(AudioFrame(pcm=SILENCE, ts=i * 0.08))]
    loop.close()
    await asyncio.sleep(0.01)
    await bus.close()
    return hits, det, seen


async def test_detects_above_threshold_once() -> None:
    hits, det, seen = await run_frames([0.1, 0.2, 0.9, 0.95, 0.1])
    assert hits == [2]  # il frame 3 è nel cooldown
    assert det.resets == 1
    assert len(seen) == 1
    assert seen[0].score == pytest.approx(0.9)  # type: ignore[attr-defined]


async def test_below_threshold_never_fires() -> None:
    hits, _, seen = await run_frames([0.39] * 20)
    assert hits == []
    assert seen == []


async def test_fires_again_after_cooldown() -> None:
    hits, det, _ = await run_frames([0.9] * 40)  # 40 frame × 80 ms = 3,2 s, cooldown 2 s
    assert len(hits) == 2
    assert hits[1] * 0.08 >= 2.0
    assert det.resets == 2


async def test_inactive_loop_ignores_frames() -> None:
    bus = EventBus()
    loop = WakeLoop(ScriptedDetector([0.99]), bus)
    loop.active = False
    assert not await loop.feed(AudioFrame(pcm=SILENCE, ts=0.0))
    loop.close()
    await bus.close()


def test_chime_is_short_and_not_clipping() -> None:
    clip = chime()
    data = np.frombuffer(clip.pcm, np.int16)
    assert 0.1 < clip.duration_s < 0.25
    assert np.abs(data).max() < 32767 * 0.3


WAKE_DIR = Path("bench/out/wake")
TTS_DIR = Path("bench/out/tts")


@pytest.mark.slow
@pytest.mark.skipif(not WAKE_DIR.exists(), reason="esegui prima bench.wake_bench / tts_bench")
def test_real_model_on_synthetic_samples() -> None:
    det = OpenWakeWordDetector()

    def max_score(path: Path) -> float:
        det.reset()
        pad = np.zeros(16_000, dtype=np.int16)  # 1 s prima e dopo, come in uno stream continuo
        pcm = np.concatenate([pad, load_16k(path), pad])
        frames = [
            pcm[i : i + FRAME_SAMPLES] for i in range(0, len(pcm) - FRAME_SAMPLES, FRAME_SAMPLES)
        ]
        return max(det.score(AudioFrame(pcm=f.tobytes(), ts=0.0)) for f in frames)

    positives = [max_score(p) for p in sorted(WAKE_DIR.glob("*.wav"))]
    negatives = [max_score(p) for p in sorted(TTS_DIR.glob("kokoro_im_nicola_*.wav"))]
    assert len(positives) == 8
    assert sum(s >= 0.4 for s in positives) >= 7  # sintetico; il target reale è sulla voce utente
    assert all(s < 0.4 for s in negatives)


async def test_inactive_frames_still_reach_detector() -> None:
    """Da inattivo il detector deve vedere l'audio: niente feature vecchie alla riattivazione."""
    bus = EventBus()
    det = ScriptedDetector([0.99, 0.99, 0.1])
    loop = WakeLoop(det, bus)
    loop.active = False
    for i in range(2):  # "Hey Jarvis" detto mentre si ascolta la frase: ignorato ma consumato
        assert not await loop.feed(AudioFrame(pcm=SILENCE, ts=i * 0.08))
    loop.active = True
    assert not await loop.feed(AudioFrame(pcm=SILENCE, ts=0.16))
    assert det.scores == []
    loop.close()
    await bus.close()
