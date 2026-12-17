"""Spike T-006: STT italiano con faster-whisper. Latenza per frase e WER.

Uso: uv run python -m bench.stt_bench [--models small,medium,large-v3-turbo] [--out file.md]
Input: bench/audio/NN.wav (registrazioni dell'utente, se presenti) e i campioni sintetici
bench/out/tts/<voce>_NN.wav (proxy: voce sintetica, non sostituisce le registrazioni).
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import jiwer

from bench.audio_utils import load_16k, normalize
from bench.common import fmt, median, table

PHRASES = Path("bench/phrases_it.txt").read_text(encoding="utf-8").splitlines()
HINT = "Jarvis, Bologna, Giulia Bianchi, Marco Rossi, parmigiano, sveglia, timer, calendario."


def sets() -> dict[str, list[tuple[Path, str]]]:
    """Gruppi di file con il testo di riferimento (frase i → file con indice i+1)."""
    groups: dict[str, list[tuple[Path, str]]] = {}
    user = [(Path(f"bench/audio/{i + 1:02d}.wav"), t) for i, t in enumerate(PHRASES)]
    if all(p.exists() for p, _ in user):
        groups["utente"] = user
    for voice in ("kokoro_im_nicola", "piper_paola-medium"):
        files = [(Path(f"bench/out/tts/{voice}_{i + 1:02d}.wav"), t) for i, t in enumerate(PHRASES)]
        if all(p.exists() for p, _ in files):
            groups[f"sintetico {voice}"] = files
    return groups


def run(model_name: str, groups: dict[str, list[tuple[Path, str]]], hint: bool) -> list[list[str]]:
    from faster_whisper import WhisperModel

    t0 = time.perf_counter()
    model = WhisperModel(
        model_name, device="cpu", compute_type="int8", download_root="models/whisper"
    )
    load_s = time.perf_counter() - t0
    rows = []
    for group, files in groups.items():
        refs, hyps, lat = [], [], []
        for path, ref in files:
            audio = load_16k(path).astype("float32") / 32768
            t = time.perf_counter()
            segments, _ = model.transcribe(
                audio,
                language="it",
                beam_size=1,
                initial_prompt=HINT if hint else None,
                vad_filter=False,
                condition_on_previous_text=False,
            )
            text = " ".join(s.text for s in segments)
            lat.append((time.perf_counter() - t) * 1000)
            refs.append(normalize(ref))
            hyps.append(normalize(text))
        wer = jiwer.wer(refs, hyps) * 100
        rows.append(
            [
                model_name,
                "sì" if hint else "no",
                group,
                fmt(median(lat)),
                fmt(max(lat)),
                fmt(wer, 1) + "%",
                fmt(load_s, 1),
            ]
        )
    return rows


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--models", default="small,medium,large-v3-turbo")
    ap.add_argument("--out", type=Path)
    ns = ap.parse_args()
    groups = sets()
    rows = []
    for name in ns.models.split(","):
        for hint in (False, True):
            rows += run(name, groups, hint)
    md = table(
        [
            "Modello",
            "initial_prompt",
            "Audio",
            "Latenza mediana ms",
            "Max ms",
            "WER",
            "Caricamento s",
        ],
        rows,
    )
    print(md)
    if ns.out:
        with ns.out.open("a", encoding="utf-8") as fh:
            fh.write(f"\n## STT faster-whisper (CPU int8, beam 1, 10 frasi)\n\n{md}\n")


if __name__ == "__main__":
    main()
