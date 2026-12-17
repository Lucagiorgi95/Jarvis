"""Registra le frasi di test dell'utente per gli spike voce (16 kHz mono, WAV).

Uso: uv run python -m bench.record            → 10 frasi in bench/audio/01..10.wav
     uv run python -m bench.record --wake     → 10 "Hey Jarvis" in bench/audio/wake_01..10.wav
Premi INVIO per iniziare ogni registrazione; dura `--seconds` secondi. I file NON vanno
nel repository (*.wav è ignorato da git).
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import sounddevice as sd
import soundfile as sf

RATE = 16000


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--wake", action="store_true")
    ap.add_argument("--seconds", type=float, default=5.0)
    ns = ap.parse_args()
    out = Path("bench/audio")
    out.mkdir(parents=True, exist_ok=True)
    if ns.wake:
        items = [(f"wake_{i:02d}", "Hey Jarvis (varia tono e distanza)") for i in range(1, 11)]
    else:
        lines = Path("bench/phrases_it.txt").read_text(encoding="utf-8").splitlines()
        items = [(f"{i:02d}", text) for i, text in enumerate(lines, 1)]
    print(f"Microfono: {sd.query_devices(kind='input')['name']}")
    for name, text in items:
        input(f"\n[{name}] Leggi: «{text}»  — INVIO per registrare {ns.seconds:.0f} s")
        audio = sd.rec(int(ns.seconds * RATE), samplerate=RATE, channels=1, dtype="int16")
        sd.wait()
        sf.write(out / f"{name}.wav", audio, RATE, subtype="PCM_16")
        print("  salvato")


if __name__ == "__main__":
    main()
