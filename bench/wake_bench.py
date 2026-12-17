"""Spike T-006: wake word "hey jarvis" con openWakeWord (modello pre-addestrato, ONNX).

Uso: uv run python -m bench.wake_bench [--out file.md]
Positivi: bench/audio/wake_NN.wav (registrazioni dell'utente, se presenti) e "Hey Jarvis"
sintetizzato da 4 voci. Negativi: le 10 frasi di bench/phrases_it.txt sintetizzate.
Riporta il punteggio massimo per clip e la soglia che separa positivi e negativi.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

from bench.audio_utils import load_16k
from bench.common import fmt, table

FRAME = 1280


def max_score(model: object, pcm: np.ndarray) -> float:
    model.reset()  # type: ignore[attr-defined]
    pad = np.zeros(16000, dtype=np.int16)  # 1 s di silenzio prima e dopo
    audio = np.concatenate([pad, pcm, pad])
    best = 0.0
    for i in range(0, len(audio) - FRAME + 1, FRAME):
        scores = model.predict(audio[i : i + FRAME])  # type: ignore[attr-defined]
        best = max(best, float(next(iter(scores.values()))))
    return best


def synth_positives() -> list[tuple[str, np.ndarray]]:
    from bench.tts_bench import ENGINES

    out = []
    for name, factory in ENGINES.items():
        synth = factory()
        for text in ("Hey Jarvis!", "Ehi Jarvis"):
            parts = list(synth(text))
            rate = parts[0][1]
            audio = np.concatenate([p for p, _ in parts])
            path = Path(f"bench/out/wake/{name.replace(' ', '_')}_{text[:3]}.wav")
            path.parent.mkdir(parents=True, exist_ok=True)
            sf.write(path, audio, rate)
            out.append((f"{name}: {text}", load_16k(path)))
    return out


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", type=Path)
    ns = ap.parse_args()
    from openwakeword import Model, get_pretrained_model_paths

    path = next(p for p in get_pretrained_model_paths() if "hey_jarvis" in p)
    model = Model(wakeword_model_paths=[path])
    positives = [
        (f"utente {p.stem}", load_16k(p)) for p in sorted(Path("bench/audio").glob("wake_*.wav"))
    ]
    positives += synth_positives()
    negatives = [
        (p.stem, load_16k(p)) for p in sorted(Path("bench/out/tts").glob("kokoro_im_nicola_*.wav"))
    ]
    negatives += [
        (p.stem, load_16k(p))
        for p in sorted(Path("bench/out/tts").glob("piper_paola-medium_*.wav"))
    ]
    pos = [(n, max_score(model, a)) for n, a in positives]
    neg = [(n, max_score(model, a)) for n, a in negatives]
    worst_neg = max(s for _, s in neg)
    rows = [["positivo", n, fmt(s, 3)] for n, s in pos] + [
        ["negativo (max)", "frasi sintetiche", fmt(worst_neg, 3)]
    ]
    for thr in (0.3, 0.5, 0.7):
        hit = sum(s >= thr for _, s in pos)
        fp = sum(s >= thr for _, s in neg)
        rows.append(
            [f"soglia {thr}", f"rilevati {hit}/{len(pos)}", f"falsi positivi {fp}/{len(neg)}"]
        )
    md = table(["Tipo", "Clip", "Punteggio max"], rows)
    print(md)
    if ns.out:
        with ns.out.open("a", encoding="utf-8") as fh:
            fh.write(f"\n## Wake word hey_jarvis (openWakeWord 0.4.0, ONNX)\n\n{md}\n")


if __name__ == "__main__":
    main()
