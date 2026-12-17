"""Spike T-005: TTFT in una conversazione append-only (ogni turno estende il prompt precedente).

È il caso reale se il ContextManager non riscrive la storia a ogni turno: il server può
riusare tutta la cache KV del turno precedente. Uso: uv run python -m bench.conversation_bench
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import httpx

from bench.common import fmt, median, stream_chat, table
from bench.llm_bench import FILLER, SYSTEM

QUESTIONS = [
    "Che cosa devo fare per la caldaia?",
    "E per il fornitore?",
    "Ricordami del regalo.",
    "Riassumi tutto in una frase.",
    "Grazie, altro?",
    "Va bene, a dopo.",
]


def run(base_url: str, model: str, start_tokens: int) -> list[float | None]:
    reps = max(1, int(start_tokens * 3.5 / len(FILLER)))
    msgs = [
        {"role": "system", "content": SYSTEM},
        {"role": "user", "content": "Appunti. " + FILLER * reps},
        {"role": "assistant", "content": "Annotato, Signore."},
    ]
    ttfts = []
    with httpx.Client(base_url=base_url, timeout=httpx.Timeout(300, connect=5)) as client:
        stream_chat(client, model, msgs[:-1], max_tokens=8)  # turno 0: riempie la cache
        for q in QUESTIONS:
            msgs.append({"role": "user", "content": q})
            res = stream_chat(client, model, msgs, max_tokens=60)
            msgs.append({"role": "assistant", "content": res.text})
            ttfts.append(res.ttft_ms)
    return ttfts


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--base-url", default="http://127.0.0.1:11434/v1")
    ap.add_argument("--model", required=True)
    ap.add_argument("--starts", default="2000,6000")
    ap.add_argument("--out", type=Path)
    ns = ap.parse_args()
    rows = []
    for start in [int(s) for s in ns.starts.split(",")]:
        t = run(ns.base_url, ns.model, start)
        rows.append([ns.model, str(start), " / ".join(fmt(x) for x in t), fmt(median(t))])
    md = table(["Modello", "Contesto iniziale", "TTFT per turno (ms)", "Mediana"], rows)
    print(md)
    if ns.out:
        with ns.out.open("a", encoding="utf-8") as fh:
            fh.write(f"\n## Conversazione append-only (6 turni, cache KV riusata)\n\n{md}\n")


if __name__ == "__main__":
    main()
