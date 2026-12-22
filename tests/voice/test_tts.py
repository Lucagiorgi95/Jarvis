"""Proposizioni, SpeechWorker e Kokoro reale (T-205)."""

from __future__ import annotations

import asyncio
import time
from collections.abc import AsyncIterator
from pathlib import Path
from uuid import uuid4

import pytest

np = pytest.importorskip("numpy")

from jarvis.core.bus import EventBus  # noqa: E402
from jarvis.core.contracts import AudioClip  # noqa: E402
from jarvis.core.events import (  # noqa: E402
    AssistantMessage,
    AssistantTextDelta,
    CancelRequested,
    ErrorOccurred,
    Event,
    PlaybackFinished,
    PlaybackStarted,
    SpeakRequest,
    StateChanged,
)
from jarvis.core.states import AssistantState as S  # noqa: E402
from jarvis.security.claims import is_action_claim  # noqa: E402
from jarvis.voice.clauses import ClauseSplitter  # noqa: E402
from jarvis.voice.runtime import tool_fillers  # noqa: E402
from jarvis.voice.tts import KokoroTTS, SpeechWorker  # noqa: E402


def split_stream(text: str) -> list[str]:
    sp = ClauseSplitter()
    out: list[str] = []
    for i, word in enumerate(text.split(" ")):
        out += sp.feed(word if i == 0 else " " + word)
    return out + sp.flush()


def test_clauses_cut_on_sentence_end() -> None:
    assert split_stream("Buongiorno, Signore. Oggi è giovedì! Serve altro?") == [
        "Buongiorno, Signore.",
        "Oggi è giovedì!",
        "Serve altro?",
    ]


def test_decimal_point_does_not_cut() -> None:
    assert split_stream("Costa 3.5 euro al chilo.") == ["Costa 3.5 euro al chilo."]


def test_first_clause_cuts_at_first_comma_only() -> None:
    """Il primo pezzo è corto (latenza); dopo si torna a frasi intere."""
    assert split_stream("Sono le 15:37, Signore. Domani piove, quindi prenda l'ombrello.") == [
        "Sono le 15:37,",
        "Signore.",
        "Domani piove, quindi prenda l'ombrello.",
    ]


def test_first_clause_rule_restarts_after_flush() -> None:
    splitter = ClauseSplitter()
    assert splitter.feed("Certo, Signore, subito. ") == ["Certo, Signore, subito."]  # < 3 parole
    splitter.flush()
    assert splitter.feed("Le luci del soggiorno, invece, ") == ["Le luci del soggiorno,"]


def test_long_clause_cuts_at_comma() -> None:
    text = (  # "Certo." è il primo pezzo: la frase lunga segue le regole normali
        "Certo. La memoria flash conserva i dati anche senza alimentazione elettrica e per "
        "questo, a differenza della RAM, resta piena."
    )
    parts = split_stream(text)
    assert len(parts) == 3
    assert parts[1].endswith("per questo,")


class FakeTTS:
    def __init__(self, delay: float = 0.0) -> None:
        self.texts: list[str] = []
        self.delay = delay

    async def synthesize(self, text: str, *, voice: str) -> AsyncIterator[AudioClip]:
        self.texts.append(text)
        await asyncio.sleep(self.delay)
        yield AudioClip(pcm=text.encode()[:200].ljust(200, b"\0"))


class FakeSink:
    def __init__(self) -> None:
        self.played: list[bytes] = []
        self.stops = 0

    def play(self, clip: AudioClip) -> None:
        self.played.append(clip.pcm)

    def stop(self) -> None:
        self.stops += 1

    async def wait_done(self) -> None:
        return None


async def make(delay: float = 0.0) -> tuple[EventBus, SpeechWorker, FakeTTS, FakeSink]:
    bus, tts, sink = EventBus(), FakeTTS(delay), FakeSink()
    worker = SpeechWorker(tts, sink, bus, voice="im_nicola", normalize=lambda s: s.upper())
    worker.start()
    return bus, worker, tts, sink


async def finish(bus: EventBus, worker: SpeechWorker) -> None:
    await worker.aclose()
    await bus.close()


async def test_deltas_become_clauses_in_order() -> None:
    bus, worker, tts, sink = await make()
    turn = uuid4()
    for word in ["Buongiorno,", "Signore.", "Sono", "le", "nove"]:
        bus.publish(AssistantTextDelta(text=word + " ", turn_id=turn))
    bus.publish(AssistantMessage(text="x", spoken_text="x", turn_id=turn))
    await asyncio.sleep(0.05)
    assert tts.texts == ["BUONGIORNO, SIGNORE.", "SONO LE NOVE"]  # normalizzatore applicato
    assert len(sink.played) == 2
    await finish(bus, worker)


async def test_speak_request_is_spoken() -> None:
    bus, worker, tts, _ = await make()
    bus.publish(SpeakRequest(text="Promemoria: chiamare Marco. Tra cinque minuti."))
    await asyncio.sleep(0.05)
    assert tts.texts == ["PROMEMORIA:", "CHIAMARE MARCO.", "TRA CINQUE MINUTI."]
    await finish(bus, worker)


async def test_cancel_drops_queue_and_stops_sink() -> None:
    bus, worker, tts, sink = await make(delay=0.2)  # sintesi lenta: lo stop cade nella prima
    worker.say("Uno. Due. Tre. Quattro. Cinque.")
    for _ in range(400):  # attende l'inizio della prima sintesi, senza sleep a tempo
        if tts.texts:
            break
        await asyncio.sleep(0.005)
    bus.publish(CancelRequested(reason="stop"))
    await asyncio.sleep(0.3)
    assert len(tts.texts) <= 2
    assert sink.stops == 1
    worker.say("Dopo.")  # il worker resta utilizzabile
    await asyncio.sleep(0.3)
    assert tts.texts[-1] == "DOPO."
    await finish(bus, worker)


MODELS = Path("models/kokoro")


@pytest.mark.slow
@pytest.mark.skipif(not (MODELS / "kokoro-v1.0.onnx").exists(), reason="scripts/setup_models.py")
async def test_real_kokoro_first_clause_latency() -> None:
    tts = KokoroTTS(MODELS)
    async for _ in tts.synthesize("Pronto.", voice="im_nicola"):  # riscaldamento
        pass
    start = time.perf_counter()
    clips = [c async for c in tts.synthesize("Buongiorno, Signore.", voice="im_nicola")]
    elapsed = time.perf_counter() - start
    tts.close()
    print(f"prima proposizione: {elapsed:.2f} s, audio {clips[0].duration_s:.2f} s")
    assert clips[0].sample_rate == 24_000
    assert 0.5 < clips[0].duration_s < 3
    assert elapsed <= 0.8


async def test_unexpected_engine_error_does_not_kill_worker() -> None:
    bus, worker, tts, sink = await make()
    errors: list[Event] = []

    async def record(ev: Event) -> None:
        errors.append(ev)

    bus.subscribe(ErrorOccurred, record)
    calls = 0
    original = tts.synthesize

    async def flaky(text: str, *, voice: str) -> AsyncIterator[AudioClip]:
        nonlocal calls
        calls += 1
        if calls == 1:
            raise RuntimeError("onnx esploso")
        async for clip in original(text, voice=voice):
            yield clip

    tts.synthesize = flaky  # type: ignore[method-assign]
    worker.say("Prima frase.")
    worker.say("Seconda frase.")
    await asyncio.sleep(0.1)
    assert len(sink.played) == 1  # la seconda è stata detta: il worker è vivo
    assert len(errors) == 1
    await finish(bus, worker)


def test_first_clause_breaks_before_preposition_without_comma() -> None:
    assert split_stream("La Divina Commedia è stata scritta da Dante Alighieri, Signore.") == [
        "La Divina Commedia è stata scritta",
        "da Dante Alighieri, Signore.",
    ]
    assert split_stream("Fa 56, Signore.") == ["Fa 56, Signore."]  # breve: un pezzo solo


def test_fillers_never_claim_an_action() -> None:
    assert not [f for f in tool_fillers("Signore") if is_action_claim(f)]


async def filler_rig(after_s: float) -> tuple[EventBus, SpeechWorker, FakeSink, list[Event]]:
    bus, sink, seen = EventBus(), FakeSink(), []

    async def record(ev: Event) -> None:
        seen.append(ev)

    bus.subscribe(PlaybackStarted, record)
    bus.subscribe(PlaybackFinished, record)
    worker = SpeechWorker(
        FakeTTS(), sink, bus, voice="v", fillers=("Un attimo.", "Vediamo."), filler_after_s=after_s
    )
    worker.start()
    await asyncio.sleep(0.05)
    assert not sink.played  # solo preparate
    return bus, worker, sink, seen


def said(sink: FakeSink) -> list[bytes]:
    return [p.rstrip(b"\0") for p in sink.played]


async def test_filler_once_per_slow_turn_before_the_answer() -> None:
    bus, worker, sink, seen = await filler_rig(0.0)
    turn = uuid4()
    for old, new in [(S.IDLE, S.THINKING), (S.THINKING, S.ACTING), (S.ACTING, S.THINKING)]:
        bus.publish(StateChanged(old=old, new=new, turn_id=turn))
        await asyncio.sleep(0.03)
    assert said(sink) == [b"Un attimo."]
    assert not seen  # lo stato del turno non cambia e il microfono non si riapre

    bus.publish(AssistantTextDelta(text="Sono 56. ", turn_id=turn))
    bus.publish(AssistantMessage(text="x", spoken_text="x", turn_id=turn))
    await asyncio.sleep(0.05)
    assert said(sink) == [b"Un attimo.", b"Sono 56."]
    assert [type(e) for e in seen] == [PlaybackStarted, PlaybackFinished]

    bus.publish(StateChanged(old=S.IDLE, new=S.THINKING, turn_id=uuid4()))
    await asyncio.sleep(0.05)
    assert said(sink)[-1] == b"Vediamo."  # a rotazione
    bus.publish(CancelRequested(reason="basta"))
    await asyncio.sleep(0.05)
    assert sink.stops == 1
    await finish(bus, worker)


@pytest.mark.parametrize(
    "event",
    [
        AssistantTextDelta(text="Controllo "),
        CancelRequested(reason="basta"),
        StateChanged(old=S.ACTING, new=S.AWAITING_CONFIRMATION),
    ],
)
async def test_no_filler_when_the_turn_moves_on_in_time(event: Event) -> None:
    bus, worker, sink, _ = await filler_rig(0.15)
    bus.publish(StateChanged(old=S.IDLE, new=S.THINKING, turn_id=uuid4()))
    await asyncio.sleep(0.03)
    bus.publish(event)
    await asyncio.sleep(0.25)
    assert not sink.played
    await finish(bus, worker)
