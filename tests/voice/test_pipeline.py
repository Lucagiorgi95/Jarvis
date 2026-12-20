"""Pipeline vocale end-to-end con motori finti: wake → STT → LLM → TTS, barge-in (T-207a)."""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator, Callable
from dataclasses import dataclass, field

import pytest

pytest.importorskip("numpy")

from jarvis.core.bus import EventBus
from jarvis.core.contracts import FRAME_SAMPLES, AudioClip, AudioFrame, Transcript
from jarvis.core.events import (
    AudioLevel,
    CancelRequested,
    ConfirmationResolved,
    Event,
    ListenRequested,
    PlaybackFinished,
    PrivacyChanged,
    SpeechEnded,
    StateChanged,
    UserTextInput,
    WakeWordDetected,
)
from jarvis.core.orchestrator import Orchestrator
from jarvis.core.states import AssistantState as S
from jarvis.voice.normalize import normalize_it
from jarvis.voice.pipeline import VoicePipeline
from jarvis.voice.stt import SttWorker
from jarvis.voice.tts import SpeechWorker
from jarvis.voice.vad import Endpointer, EndpointState
from jarvis.voice.wake import WakeLoop
from tests.fakes import FakeContextBuilder, FakeLLM


def frame(kind: str, i: int) -> AudioFrame:
    """'W' = wake word, 'S' = parlato, '.' = silenzio (i finti leggono il primo byte)."""
    return AudioFrame(pcm=kind.encode() * (FRAME_SAMPLES * 2), ts=i * 0.08)


class MarkerWake:
    def score(self, f: AudioFrame) -> float:
        return 0.9 if f.pcm[:1] == b"W" else 0.0

    def reset(self) -> None: ...


class MarkerVAD:
    def speech_prob(self, f: AudioFrame) -> float:
        return 0.9 if f.pcm[:1] == b"S" else 0.0

    def reset(self) -> None: ...


class FakeSTT:
    async def transcribe(
        self, clip: AudioClip, *, language: str = "it", hint: str | None = None
    ) -> Transcript:
        return Transcript(text="che ore sono")


class FakeTTS:
    async def synthesize(self, text: str, *, voice: str) -> AsyncIterator[AudioClip]:
        yield AudioClip(pcm=text.encode())


@dataclass
class Sink:
    """Riproduzione finta: `hold=True` la tiene "in corso" finché qualcuno chiama stop()."""

    hold: bool = False
    played: list[str] = field(default_factory=list)
    stops: int = 0
    _done: asyncio.Event = field(default_factory=asyncio.Event)

    def play(self, clip: AudioClip) -> None:
        self.played.append(clip.pcm.decode())
        if not self.hold:
            self._done.set()

    def stop(self) -> None:
        self.stops += 1
        self._done.set()

    async def wait_done(self) -> None:
        await self._done.wait()


async def build(sink: Sink, *, follow_up_s: float = 0.0) -> tuple[EventBus, VoicePipeline, list]:
    bus = EventBus()
    seen: list[Event] = []

    async def record(ev: Event) -> None:
        seen.append(ev)

    bus.subscribe("*", record)
    orch = Orchestrator(
        bus,
        FakeLLM(["Sono le 16:30."]),
        FakeContextBuilder(),
        speech_text=normalize_it,
        follow_up=follow_up_s > 0,
        voice_output=True,
    )
    orch.start()
    SttWorker(FakeSTT(), bus).start()
    SpeechWorker(FakeTTS(), sink, bus, voice="v", normalize=normalize_it).start()
    pipeline = VoicePipeline(
        bus,
        _never(),
        WakeLoop(MarkerWake(), bus),
        Endpointer(MarkerVAD(), bus, no_speech_timeout_s=1.0),
        follow_up_s=follow_up_s,
        deaf_s=0.0,
        clock=lambda: 0.0,
    )
    pipeline.start()  # iscrizioni al bus; la sorgente finta non produce frame
    return bus, pipeline, seen


async def _never() -> AsyncIterator[AudioFrame]:
    await asyncio.Event().wait()
    yield frame(".", 0)  # pragma: no cover


async def feed(pipeline: VoicePipeline, script: str, start: int = 0) -> int:
    for i, kind in enumerate(script, start):
        await pipeline.process(frame(kind, i))
    await asyncio.sleep(0.1)
    return start + len(script)


async def until(cond: Callable[[], bool], limit_s: float = 3.0) -> None:
    """Attende una condizione (i passaggi sul bus sono asincroni: niente sleep fissi)."""
    for _ in range(int(limit_s / 0.01)):
        if cond():
            return
        await asyncio.sleep(0.01)
    raise AssertionError("condizione non raggiunta")


def states(seen: list[Event]) -> list[tuple[S, S]]:
    return [(e.old, e.new) for e in seen if isinstance(e, StateChanged)]


async def test_wake_question_answer_back_to_idle() -> None:
    sink = Sink()
    bus, pipeline, seen = await build(sink)
    await feed(pipeline, ".W" + "S" * 6 + "." * 10)
    chain = states(seen)
    assert chain[:3] == [
        (S.IDLE, S.LISTENING),
        (S.LISTENING, S.TRANSCRIBING),
        (S.TRANSCRIBING, S.THINKING),
    ]
    assert chain[-1][1] is S.IDLE
    assert (S.THINKING, S.SPEAKING) in chain  # T-209: nessun IDLE prima dell'audio
    assert (S.THINKING, S.IDLE) not in chain
    assert sink.played == ["Sono le sedici e trenta."]  # normalizzato prima del TTS
    await pipeline.stop()
    await bus.close()


async def test_barge_in_stops_audio_and_listens() -> None:
    sink = Sink(hold=True)  # la risposta resta "in riproduzione"
    bus, pipeline, seen = await build(sink)
    i = await feed(pipeline, ".W" + "S" * 6 + "." * 10)
    assert states(seen)[-1][1] is S.SPEAKING
    await feed(pipeline, "." * 25 + "W", i)  # "Hey Jarvis" sopra la risposta (dopo il cooldown)
    assert sink.stops == 1
    assert states(seen)[-1] == (S.IDLE, S.LISTENING)
    await pipeline.stop()
    await bus.close()


async def test_no_echo_transcribed_while_speaking() -> None:
    sink = Sink(hold=True)
    bus, pipeline, seen = await build(sink)
    i = await feed(pipeline, ".W" + "S" * 6 + "." * 10)
    await feed(pipeline, "S" * 20 + "." * 10, i)  # la voce di Jarvis rientra nel microfono
    assert len([e for e in seen if isinstance(e, SpeechEnded)]) == 1
    await pipeline.stop()
    await bus.close()


async def test_wake_without_speech_times_out_to_idle() -> None:
    bus, pipeline, seen = await build(Sink())
    await feed(pipeline, ".W" + "." * 15)
    assert states(seen) == [(S.IDLE, S.LISTENING), (S.LISTENING, S.IDLE)]
    await pipeline.stop()
    await bus.close()


async def test_follow_up_accepts_question_without_wake_word() -> None:
    sink = Sink()
    bus, pipeline, seen = await build(sink, follow_up_s=2.0)
    i = await feed(pipeline, ".W" + "S" * 6 + "." * 10)
    await until(lambda: pipeline._endpointer.state is EndpointState.WAITING)  # follow-up armato
    assert states(seen)[-1][1] is S.FOLLOW_UP
    await feed(pipeline, "S" * 6 + "." * 10, i)  # seconda domanda senza "Hey Jarvis"
    await until(lambda: len([e for e in seen if isinstance(e, SpeechEnded)]) == 2)
    assert (S.FOLLOW_UP, S.LISTENING) in states(seen)
    await pipeline.stop()
    await bus.close()


async def test_wake_detector_sees_frames_during_capture() -> None:
    """Regressione T-208: senza questi frame openWakeWord riscattava su feature vecchie."""
    seen: list[bytes] = []

    class CountingWake(MarkerWake):
        def score(self, f: AudioFrame) -> float:
            seen.append(f.pcm[:1])
            return super().score(f)

    bus = EventBus()
    pipeline = VoicePipeline(
        bus,
        _never(),
        WakeLoop(CountingWake(), bus),
        Endpointer(MarkerVAD(), bus, no_speech_timeout_s=1.0),
        deaf_s=0.0,
        clock=lambda: 0.0,
    )
    await feed(pipeline, ".W" + "S" * 6 + "." * 10)
    assert seen.count(b"S") == 6  # la frase arriva anche al detector (che la ignora)
    await pipeline.stop()
    await bus.close()


async def test_silence_does_not_cancel_a_pending_confirmation() -> None:
    """Con una conferma in attesa il silenzio non annulla il turno: si può rispondere dall'HUD."""
    bus, pipeline, seen = await build(Sink(), follow_up_s=0.5)
    bus.publish(StateChanged(old=S.ACTING, new=S.AWAITING_CONFIRMATION))
    await asyncio.sleep(0.02)
    bus.publish(PlaybackFinished())  # fine della domanda "Procedo?": si ascolta la risposta
    await asyncio.sleep(0.02)
    await feed(pipeline, "." * 40)
    assert not [e for e in seen if isinstance(e, CancelRequested)]
    await pipeline.stop()
    await bus.close()


async def test_push_to_talk_listens_without_wake_word() -> None:
    bus, pipeline, seen = await build(Sink())
    bus.publish(ListenRequested())
    await asyncio.sleep(0.05)
    assert states(seen) == [(S.IDLE, S.LISTENING)]
    await feed(pipeline, "S" * 6 + "." * 10)
    assert any(isinstance(e, SpeechEnded) for e in seen)
    levels = [e.level for e in seen if isinstance(e, AudioLevel)]
    assert levels and all(0 <= v <= 1 for v in levels)
    await pipeline.stop()
    await bus.close()


async def test_private_mode_ignores_everything_until_reactivated() -> None:
    bus, pipeline, seen = await build(Sink(), follow_up_s=0.5)
    bus.publish(UserTextInput(text="Jarvis, modalità privata", source="hud"))
    await until(lambda: pipeline.private)
    i = await feed(pipeline, ".W" + "S" * 6 + "." * 10)
    bus.publish(ListenRequested())
    await asyncio.sleep(0.05)
    assert not [e for e in seen if isinstance(e, WakeWordDetected | SpeechEnded)]
    assert states(seen)[-1][1] is S.IDLE  # dopo la conferma a voce nessun ascolto di follow-up
    bus.publish(PrivacyChanged(on=False))
    await until(lambda: not pipeline.private)
    await feed(pipeline, "." * 25 + "W", i)
    assert [e for e in seen if isinstance(e, WakeWordDetected)]
    await pipeline.stop()
    await bus.close()


@pytest.mark.parametrize(
    "event",
    [
        CancelRequested(reason="pulsante HUD"),
        UserTextInput(text="che ore sono", source="hud"),
        ConfirmationResolved(call_id="c", approved=True, via="hud"),
    ],
)
async def test_listening_ends_when_the_user_moves_on(event: Event) -> None:
    """Esc, testo scritto o pulsante: il microfono smette di ascoltare e il silenzio che segue
    non annulla il turno successivo."""
    bus, pipeline, seen = await build(Sink())
    bus.publish(ListenRequested())
    await asyncio.sleep(0.05)
    bus.publish(event)
    await asyncio.sleep(0.05)
    before = len([e for e in seen if isinstance(e, CancelRequested)])
    await feed(pipeline, "S" * 6 + "." * 40)
    assert len([e for e in seen if isinstance(e, CancelRequested)]) == before
    assert not [e for e in seen if isinstance(e, SpeechEnded)]
    await pipeline.stop()
    await bus.close()
