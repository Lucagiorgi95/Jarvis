"""Spike T-006: TTS italiano (Kokoro e Piper). Tempo al primo audio e real-time factor.

Uso: uv run python -m bench.tts_bench [--out bench/results/voice_<data>.md]
Salva i campioni in bench/out/tts/<voce>_<n>.wav (da ascoltare e votare 1–5).
"""

from __future__ import annotations

import argparse
import sys
import time
from collections.abc import Callable, Iterator
from pathlib import Path

import numpy as np
import soundfile as sf

from bench.common import fmt, median, table

PHRASES = Path("bench/phrases_it.txt").read_text(encoding="utf-8").splitlines()
LONG = (
    "Buongiorno Signore, oggi a Bologna è previsto sole al mattino e qualche nuvola nel pomeriggio."
)
OUT = Path("bench/out/tts")
Chunks = Iterator[tuple[np.ndarray, int]]  # (campioni float32, sample rate)


def kokoro_engine(voice: str) -> Callable[[str], Chunks]:
    from kokoro_onnx import Kokoro

    k = Kokoro("models/kokoro/kokoro-v1.0.onnx", "models/kokoro/voices-v1.0.bin")

    def synth(text: str) -> Chunks:
        samples, rate = k.create(text, voice=voice, speed=1.0, lang="it")
        yield np.asarray(samples, dtype=np.float32), rate

    return synth


def piper_engine(name: str) -> Callable[[str], Chunks]:
    from piper import PiperVoice

    v = PiperVoice.load(f"models/piper/{name}.onnx")

    def synth(text: str) -> Chunks:
        for chunk in v.synthesize(text):
            yield chunk.audio_int16_array.astype(np.float32) / 32768, chunk.sample_rate

    return synth


ENGINES: dict[str, Callable[[], Callable[[str], Chunks]]] = {
    "kokoro if_sara": lambda: kokoro_engine("if_sara"),
    "kokoro im_nicola": lambda: kokoro_engine("im_nicola"),
    "piper paola-medium": lambda: piper_engine("it_IT-paola-medium"),
    "piper riccardo-x_low": lambda: piper_engine("it_IT-riccardo-x_low"),
}


def measure(name: str, synth: Callable[[str], Chunks]) -> list[str]:
    ttfa, rtf = [], []
    for i, text in enumerate([LONG, *PHRASES]):
        start = time.perf_counter()
        parts, first = [], None
        rate = 16000
        for samples, sr in synth(text):
            rate = sr
            first = first or time.perf_counter() - start
            parts.append(samples)
        total = time.perf_counter() - start
        audio = np.concatenate(parts)
        rtf.append(total / (len(audio) / rate))
        if i == 0:
            ttfa.append(first * 1000 if first else None)
        sf.write(OUT / f"{name.replace(' ', '_')}_{i:02d}.wav", audio, rate)
    return [name, fmt(ttfa[0]), fmt(median(rtf), 2), str(rate)]


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", type=Path)
    ns = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for name, factory in ENGINES.items():
        t0 = time.perf_counter()
        synth = factory()
        synth("Prova.")  # warm-up
        rows.append([*measure(name, synth), fmt((time.perf_counter() - t0), 1)])
    md = table(
        ["Voce", "Primo audio ms (frase 15 parole)", "RTF mediano", "Hz", "Tempo tot. s"], rows
    )
    print(md)
    if ns.out:
        with ns.out.open("a", encoding="utf-8") as fh:
            fh.write(f"\n## TTS (CPU, Ryzen 5 3600)\n\n{md}\n")


if __name__ == "__main__":
    main()
