"""VAD ed endpointing (T-203)."""

from __future__ import annotations

import asyncio
from pathlib import Path

import pytest

np = pytest.importorskip("numpy")

from bench.audio_utils import load_16k  # noqa: E402
from jarvis.core.bus import EventBus  # noqa: E402
from jarvis.core.contracts import FRAME_SAMPLES, AudioFrame  # noqa: E402
from jarvis.core.events import Event, SpeechEnded, SpeechStarted  # noqa: E402
from jarvis.voice.vad import Endpointer, EndpointState, SileroVAD  # noqa: E402

FRAME = bytes(FRAME_SAMPLES * 2)
S = EndpointState


class ScriptedVAD:
    def __init__(self, probs: list[float]) -> None:
        self.probs = probs
        self.resets = 0

    def speech_prob(self, frame: AudioFrame) -> float:
        return self.probs.pop(0) if self.probs else 0.0

    def reset(self) -> None:
        self.resets += 1


async def run(probs: list[float], **kw: object) -> tuple[list[S], list[Event], ScriptedVAD]:
    bus = EventBus()
    seen: list[Event] = []

    async def record(ev: Event) -> None:
        seen.append(ev)

    bus.subscribe("*", record)
    vad = ScriptedVAD(list(probs))
    ep = Endpointer(vad, bus, **kw)  # type: ignore[arg-type]
    ep.arm()
    states = []
    for i in range(len(probs)):
        states.append(await ep.feed(AudioFrame(pcm=FRAME, ts=i * 0.08)))
        if states[-1] in (S.ENDED, S.TIMEOUT):
            break
    ep.close()
    await asyncio.sleep(0.01)
    await bus.close()
    return states, seen, vad


def clip_frames(seen: list[Event]) -> int:
    ended = [e for e in seen if isinstance(e, SpeechEnded)]
    assert len(ended) == 1
    return len(ended[0].clip.pcm) // len(FRAME)


async def test_short_pause_does_not_cut_and_700ms_closes() -> None:
    probs = [0.9] * 5 + [0.1] * 5 + [0.9] * 5 + [0.1] * 20
    states, seen, vad = await run(probs)
    assert states[-1] is S.ENDED
    assert len(states) == 15 + 8  # 700 ms = 8 frame di silenzio dopo il secondo blocco
    assert [type(e) for e in seen] == [SpeechStarted, SpeechEnded]
    assert clip_frames(seen) == 15 + 3  # silenzio finale tagliato a 240 ms
    assert vad.resets == 1


async def test_max_utterance_closes() -> None:
    states, seen, _ = await run([0.9] * 400, max_utterance_s=2.0)
    assert states[-1] is S.ENDED
    assert clip_frames(seen) == 25  # 2 s


async def test_no_speech_times_out() -> None:
    states, seen, _ = await run([0.0] * 100, no_speech_timeout_s=1.0)
    assert states[-1] is S.TIMEOUT
    assert len(states) == 12
    assert seen == []


async def test_single_blip_is_ignored() -> None:
    states, seen, _ = await run([0.0, 0.95, 0.0, 0.0, 0.0], no_speech_timeout_s=10.0)
    assert set(states) == {S.WAITING}
    assert seen == []


async def test_idle_ignores_frames_until_armed() -> None:
    bus = EventBus()
    ep = Endpointer(ScriptedVAD([0.9] * 10), bus)
    assert await ep.feed(AudioFrame(pcm=FRAME, ts=0)) is S.IDLE
    ep.arm([AudioFrame(pcm=FRAME, ts=0)])
    assert await ep.feed(AudioFrame(pcm=FRAME, ts=0.08)) is S.WAITING
    assert await ep.feed(AudioFrame(pcm=FRAME, ts=0.16)) is S.SPEECH
    ep.disarm()
    assert await ep.feed(AudioFrame(pcm=FRAME, ts=0.24)) is S.IDLE
    ep.close()
    await bus.close()


TTS = sorted(Path("bench/out/tts").glob("kokoro_im_nicola_*.wav"))


@pytest.mark.slow
@pytest.mark.skipif(not TTS, reason="esegui prima bench.tts_bench")
async def test_real_silero_endpoints_a_sentence() -> None:
    speech = load_16k(TTS[0])
    pad = np.zeros(16_000, dtype=np.int16)
    audio = np.concatenate([pad, speech, pad, pad])
    bus = EventBus()
    seen: list[Event] = []

    async def record(ev: Event) -> None:
        seen.append(ev)

    bus.subscribe(SpeechEnded, record)
    ep = Endpointer(SileroVAD(), bus)
    ep.arm()
    state = S.WAITING
    for i in range(0, audio.size - FRAME_SAMPLES, FRAME_SAMPLES):
        state = await ep.feed(AudioFrame(pcm=audio[i : i + FRAME_SAMPLES].tobytes(), ts=0))
        if state is S.ENDED:
            break
    ep.close()
    await asyncio.sleep(0.01)
    await bus.close()
    assert state is S.ENDED
    clip_s = seen[0].clip.duration_s  # type: ignore[attr-defined]
    speech_s = speech.size / 16_000
    assert speech_s - 0.3 <= clip_s <= speech_s + 0.7, (clip_s, speech_s)
