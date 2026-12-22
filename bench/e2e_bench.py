"""T-208: latenze vocali end-to-end con i motori veri (STT, LLM, TTS) e audio sintetico.

Al posto del microfono una sorgente in tempo reale emette silenzio e, a comando, i WAV di
prova; al posto dell'altoparlante un sink simulato rispetta la durata dei clip (così il
barge-in interrompe davvero una riproduzione in corso). Nessun suono esce dalle casse.

    uv run python -m bench.e2e_bench [--turns 8] [--barge 3] [--tools] [--out FILE.md]
"""

from __future__ import annotations

import argparse
import asyncio
import contextlib
import math
import sys
import time
from collections.abc import AsyncIterator
from datetime import date
from pathlib import Path

import numpy as np

from bench.audio_utils import load_16k
from jarvis.core.config import JarvisConfig, load
from jarvis.core.contracts import FRAME_SAMPLES, SAMPLE_RATE, AudioClip, AudioFrame
from jarvis.core.events import (
    AssistantTextDelta,
    BargeIn,
    Event,
    PlaybackFinished,
    PlaybackStarted,
    SpeechEnded,
    TranscriptReady,
    WakeWordDetected,
)
from jarvis.live import start_voice
from jarvis.voice.audio_io import resample
from jarvis.voice.runtime import load_engines
from jarvis.voice.tts import KokoroTTS

WAKE_WAV = Path("bench/out/wake/piper_paola-medium_Hey.wav")  # sintetico (score 0,99)
USER_VOICE = "if_sara"  # voce diversa da quella di Jarvis
QUESTIONS = [
    "Che ore sono?",
    "Quanto fa sette per otto?",
    "Qual è la capitale della Spagna?",
    "Come si dice grazie in inglese?",
    "Che giorno è oggi?",
    "Quanti minuti ci sono in tre ore?",
    "Dammi un consiglio per dormire meglio.",
    "Chi ha scritto la Divina Commedia?",
    "Quanto dista la Luna dalla Terra?",
    "Che tempo fa di solito a Milano in inverno?",
    "Mi suggerisci un nome per un gatto?",
    "Quanti giorni ha febbraio quest'anno?",
    "Come si prepara un caffè con la moka?",
    "Qual è il fiume più lungo d'Italia?",
    "Quanto fa il venti per cento di centocinquanta?",
    "Mi ricordi perché il cielo è blu?",
]
TOOL_QUESTIONS = [  # turni con strumenti (T-310); durate lunghe: nessun avviso durante il giro
    "Imposta un timer di quaranta minuti.",
    "Quanto fa trecentoquarantadue per diciassette?",
    "Quanta memoria libera ha il computer?",
    "Ricordami di chiamare Marco tra due ore.",
    "Quali timer sono attivi?",
    "Quanto fa il diciotto per cento di duecentocinquanta?",
    "Imposta un timer di un'ora per la lavatrice.",
    "Quali promemoria ho?",
]
LONG_QUESTION = "Mi racconti in dieci frasi la storia dell'Impero romano?"


class LiveFeed:
    """Sorgente in tempo reale: silenzio, oppure i campioni accodati con `say()`."""

    def __init__(self) -> None:
        self._pending = np.zeros(0, np.int16)
        self._done: asyncio.Event | None = None
        self.last_sample_t = 0.0  # istante in cui è uscito l'ultimo campione di `say()`

    async def say(self, pcm: np.ndarray) -> float:
        self._pending = np.concatenate([self._pending, pcm.astype(np.int16)])
        self._done = asyncio.Event()
        await self._done.wait()
        return self.last_sample_t

    async def frames(self) -> AsyncIterator[AudioFrame]:
        step, start, n = FRAME_SAMPLES / SAMPLE_RATE, time.monotonic(), 0
        while True:
            await asyncio.sleep(max(0.0, start + n * step - time.monotonic()))
            n += 1
            chunk, self._pending = self._pending[:FRAME_SAMPLES], self._pending[FRAME_SAMPLES:]
            if chunk.size < FRAME_SAMPLES:
                chunk = np.concatenate([chunk, np.zeros(FRAME_SAMPLES - chunk.size, np.int16)])
            now = time.monotonic()
            yield AudioFrame(pcm=chunk.tobytes(), ts=now)
            if self._done is not None and self._pending.size == 0:
                self.last_sample_t = now
                self._done.set()
                self._done = None


class SimSink:
    """Altoparlante simulato: `wait_done` dura quanto l'audio, `stop` lo tronca."""

    def __init__(self) -> None:
        self._until = 0.0
        self._stopped = asyncio.Event()
        self.plays: list[float] = []
        self.stops: list[float] = []
        self.instant = False  # non attende la durata dei clip: giro più breve, stessi istanti

    def play(self, clip: AudioClip) -> None:
        now = time.monotonic()
        self.plays.append(now)
        self._until = max(self._until, now) + len(clip.pcm) / 2 / clip.sample_rate
        self._stopped.clear()

    def stop(self) -> None:
        self.stops.append(time.monotonic())
        self._until = 0.0
        self._stopped.set()

    async def wait_done(self) -> None:
        while (
            not self.instant
            and (left := self._until - time.monotonic()) > 0
            and not self._stopped.is_set()
        ):
            with contextlib.suppress(TimeoutError):  # play() può allungare l'attesa
                await asyncio.wait_for(self._stopped.wait(), left)


class Marks:
    """Primo istante di ogni tipo di evento dall'ultimo `reset()`."""

    TYPES = (
        WakeWordDetected,
        SpeechEnded,
        TranscriptReady,
        AssistantTextDelta,
        PlaybackStarted,
        PlaybackFinished,
        BargeIn,
    )

    def __init__(self) -> None:
        self.t: dict[str, float] = {}

    def reset(self) -> None:
        self.t = {}

    async def on_event(self, event: Event) -> None:
        self.t.setdefault(type(event).__name__, time.monotonic())

    async def wait(self, name: str, limit_s: float = 30.0) -> float:
        end = time.monotonic() + limit_s
        while name not in self.t:
            if time.monotonic() > end:
                raise TimeoutError(name)
            await asyncio.sleep(0.01)
        return self.t[name]


async def synth_16k(tts: KokoroTTS, text: str) -> np.ndarray:
    clips = [c async for c in tts.synthesize(text, voice=USER_VOICE)]
    pcm = np.concatenate([np.frombuffer(c.pcm, np.int16) for c in clips])
    return resample(pcm, clips[0].sample_rate, SAMPLE_RATE).astype(np.int16)


async def one_turn(
    feed: LiveFeed, marks: Marks, sink: SimSink, wake: np.ndarray, question: np.ndarray
) -> dict[str, float]:
    marks.reset()
    sink.instant = True
    plays_before = len(sink.plays)
    wake_end = await feed.say(wake)
    detected = await marks.wait("WakeWordDetected")
    chime = sink.plays[plays_before] if len(sink.plays) > plays_before else float("nan")
    await asyncio.sleep(0.4)
    await feed.say(question)
    ended = await marks.wait("SpeechEnded")
    await marks.wait("PlaybackFinished", limit_s=60)
    t = marks.t
    spoken = [p for p in sink.plays[plays_before:] if p > ended]  # il segnale viene prima
    return {
        "wake_detect": (detected - wake_end) * 1000,
        "wake_chime": (chime - wake_end) * 1000,
        "stt": (t["TranscriptReady"] - ended) * 1000,
        "first_token": (t["AssistantTextDelta"] - ended) * 1000,
        "first_word": (spoken[0] - ended) * 1000 if spoken else float("nan"),
        "first_audio": (t["PlaybackStarted"] - ended) * 1000,
    }


async def barge_turn(
    feed: LiveFeed, marks: Marks, sink: SimSink, wake: np.ndarray, question: np.ndarray
) -> dict[str, float]:
    marks.reset()
    sink.instant = False
    await feed.say(wake)
    await asyncio.sleep(0.4)
    await feed.say(question)
    await marks.wait("PlaybackStarted", limit_s=60)
    await asyncio.sleep(1.0)
    marks.reset()
    stops_before = len(sink.stops)
    wake_end = await feed.say(wake)  # "Hey Jarvis" sopra la risposta
    barge = await marks.wait("BargeIn")
    await asyncio.sleep(0.3)
    stop = sink.stops[stops_before] if len(sink.stops) > stops_before else float("nan")
    await asyncio.sleep(6.0)  # l'ascolto aperto dal barge-in scade (nessuno parla)
    return {"barge_detect": (barge - wake_end) * 1000, "barge_stop": (stop - barge) * 1000}


def trim_silence(pcm: np.ndarray, level: int = 500) -> np.ndarray:
    """Taglia il silenzio ai bordi: "fine wake word" = fine del parlato, non del file."""
    loud = np.flatnonzero(np.abs(pcm.astype(np.int32)) > level)
    return pcm[loud[0] : loud[-1] + 1] if loud.size else pcm


def pct(values: list[float], q: float) -> float:
    """Percentile con interpolazione lineare (P50 = mediana vera)."""
    ok = sorted(v for v in values if not math.isnan(v))
    if not ok:
        return float("nan")
    pos = q * (len(ok) - 1)
    lo, hi = math.floor(pos), math.ceil(pos)
    return ok[lo] + (ok[hi] - ok[lo]) * (pos - lo)


def report(turns: list[dict[str, float]], barges: list[dict[str, float]]) -> str:
    rows = [
        ("Fine parlato → TranscriptReady (STT)", "stt", turns, "300"),
        ("Fine parlato → primo token LLM", "first_token", turns, "900"),
        (
            "**Fine parlato → prima parola** (frase breve o risposta)",
            "first_word",
            turns,
            "**1500**",
        ),
        ("**Fine parlato → primo audio della risposta**", "first_audio", turns, "**1500**"),
        ("Fine wake word → rilevamento", "wake_detect", turns, "—"),
        ("**Fine wake word → segnale (chime)**", "wake_chime", turns, "**300**"),
        ("Fine wake word → BargeIn", "barge_detect", barges, "—"),
        ("**BargeIn → stop riproduzione**", "barge_stop", barges, "**200**"),
    ]
    lines = ["| Misura | N | P50 ms | P95 ms | Budget ms |", "|---|---|---|---|---|"]
    for label, key, data, budget in rows:
        vals = [d[key] for d in data]
        lines.append(
            f"| {label} | {len(vals)} | {pct(vals, 0.5):.0f} | {pct(vals, 0.95):.0f} | {budget} |"
        )
    if turns:
        lines.append(
            f"\nPrimo turno (cache LLM fredda): primo audio {turns[0]['first_audio']:.0f} ms, "
            f"primo token {turns[0]['first_token']:.0f} ms."
        )
    return "\n".join(lines)


async def run(cfg: JarvisConfig, texts: list[str], n_barge: int) -> str:
    engines = await asyncio.to_thread(load_engines, cfg)
    user_tts = KokoroTTS(cfg.app.models_dir / "kokoro", lang="it")
    wake = trim_silence(load_16k(WAKE_WAV))
    questions = [await synth_16k(user_tts, q) for q in texts]
    long_q = await synth_16k(user_tts, LONG_QUESTION)
    feed, sink, marks = LiveFeed(), SimSink(), Marks()
    app, voice = await start_voice(
        cfg, engines=engines, frames=feed.frames(), sink=sink, write=lambda s: None
    )
    for etype in Marks.TYPES:
        app.bus.subscribe(etype, marks.on_event, name="bench.marks")
    turns, barges = [], []
    try:
        for i, q in enumerate(questions):
            turns.append(await one_turn(feed, marks, sink, wake, q))
            print(f"turno {i + 1}: " + ", ".join(f"{k} {v:.0f}" for k, v in turns[-1].items()))
            await asyncio.sleep(2.5)  # oltre il cooldown della wake word
        for i in range(n_barge):
            barges.append(await barge_turn(feed, marks, sink, wake, long_q))
            print(f"barge-in {i + 1}: " + ", ".join(f"{k} {v:.0f}" for k, v in barges[-1].items()))
            await asyncio.sleep(2.5)
    finally:
        await voice.aclose()
        await app.aclose()
        user_tts.close()
    return report(turns, barges)


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--turns", type=int, default=len(QUESTIONS))
    ap.add_argument("--barge", type=int, default=3)
    ap.add_argument("--tools", action="store_true", help="solo domande che usano strumenti")
    ap.add_argument("--out", type=Path)
    ns = ap.parse_args()
    texts = (TOOL_QUESTIONS if ns.tools else QUESTIONS)[: ns.turns]
    cfg = load()
    cfg = cfg.model_copy(update={"voice": cfg.voice.model_copy(update={"follow_up_s": 0.0})})
    md = asyncio.run(run(cfg, texts, ns.barge))
    print(md)
    if ns.out:
        ns.out.parent.mkdir(parents=True, exist_ok=True)
        header = f"# Latenze end-to-end — {date.today().isoformat()}\n\n"
        ns.out.write_text(header + md + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
