"""Spike T-005: TTFT e token/s del modello runtime a diversi contesti (API compatibile OpenAI).

Uso: uv run python -m bench.llm_bench --models m1,m2 [--contexts 2000,8000,16000] [--reps 5]
Stampa solo la tabella riassuntiva; con --out la aggiunge a un file Markdown.
"""

from __future__ import annotations

import argparse
import random
import sys
from pathlib import Path

import httpx

from bench.common import fmt, median, stream_chat, table

FILLER = (
    "Il Signore ha chiesto di ricordare che la riunione con il fornitore è spostata a giovedì, "
    "che la caldaia va revisionata entro fine mese e che il regalo per Marta è già ordinato. "
)
QUESTION = "In una frase: cosa devo fare questo mese per la casa?"
SYSTEM = "Sei Jarvis, assistente vocale italiano. Rispondi in modo conciso."


def build_messages(context_tokens: int, *, cached: bool) -> list[dict[str, str]]:
    """Prompt di circa `context_tokens` token.

    cached=False: prefisso casuale, la cache KV non aiuta (caso peggiore, primo turno).
    cached=True: prefisso fisso (system + storia), cambia solo la domanda finale: è il
    turno tipico, in cui il server riusa la cache del prefisso.
    """
    reps = max(1, int(context_tokens * 3.5 / len(FILLER)))
    nonce = "Sessione 0. " if cached else f"Sessione {random.randint(0, 10**9)}. "
    question = f"Domanda {random.randint(0, 10**6)}. {QUESTION}"
    return [
        {"role": "system", "content": SYSTEM},
        {"role": "user", "content": nonce + FILLER * reps},
        {"role": "assistant", "content": "Annotato, Signore."},
        {"role": "user", "content": question},
    ]


def _measure(client: httpx.Client, model: str, ctx: int, cached: bool, reps: int) -> list[str]:
    if cached:  # riempie la cache del prefisso (non misurato)
        stream_chat(client, model, build_messages(ctx, cached=True), max_tokens=8)
    results = [stream_chat(client, model, build_messages(ctx, cached=cached)) for _ in range(reps)]
    return [
        model,
        str(ctx),
        "sì" if cached else "no",
        fmt(median([r.prompt_tokens for r in results])),
        fmt(median([r.ttft_ms for r in results])),
        fmt(median([r.tokens_per_s for r in results]), 1),
        fmt(median([r.total_ms for r in results])),
    ]


def run(base_url: str, models: list[str], contexts: list[int], reps: int) -> list[list[str]]:
    rows = []
    with httpx.Client(base_url=base_url, timeout=httpx.Timeout(300, connect=5)) as client:
        for model in models:
            stream_chat(client, model, build_messages(500, cached=False), max_tokens=8)  # load
            for ctx in contexts:
                rows += [_measure(client, model, ctx, cached, reps) for cached in (False, True)]
    return rows


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--base-url", default="http://127.0.0.1:11434/v1")
    ap.add_argument("--models", required=True)
    ap.add_argument("--contexts", default="2000,8000,16000")
    ap.add_argument("--reps", type=int, default=5)
    ap.add_argument("--label", default="", help="nota sulla configurazione del server")
    ap.add_argument("--out", type=Path)
    ns = ap.parse_args()
    contexts = [int(c) for c in ns.contexts.split(",")]
    rows = run(ns.base_url, ns.models.split(","), contexts, ns.reps)
    headers = [
        "Modello",
        "Contesto",
        "Prefisso in cache",
        "Token prompt",
        "TTFT ms",
        "token/s",
        "Totale ms",
    ]
    md = table(headers, rows)
    print(md)
    if ns.out:
        ns.out.parent.mkdir(parents=True, exist_ok=True)
        title = f"Latenza {ns.label}".strip()
        with ns.out.open("a", encoding="utf-8") as fh:
            fh.write(f"\n## {title} (max_tokens 128, thinking off, mediana di {ns.reps})\n\n")
            fh.write(md + "\n")


if __name__ == "__main__":
    main()
