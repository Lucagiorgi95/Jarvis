"""Latenza per turno in una conversazione reale (T-307): TTFT e durata di ogni turno.

Uso: `python -m bench.turn_latency [--turns 10] [--tools] [--out bench/results/x.md]`
Richiede il server LLM locale. Nessun dato utente: frasi fisse, audit in una cartella temporanea.
"""

from __future__ import annotations

import argparse
import asyncio
import statistics
import tempfile
import time
from pathlib import Path

from jarvis.app import build_app
from jarvis.core.config import JarvisConfig, load
from jarvis.core.events import AssistantMessage, AssistantTextDelta, Event, ToolCallRequested

CHAT = [
    "Ciao Jarvis, come va oggi?",
    "Raccontami una curiosità sul mare.",
    "E una sulle montagne?",
    "Qual è il fiume più lungo d'Italia?",
    "Dammi un consiglio per dormire meglio.",
    "Che differenza c'è tra un lago e uno stagno?",
    "Suggeriscimi un libro di avventura.",
    "Perché il cielo è azzurro?",
    "Come si dice grazie in giapponese?",
    "Grazie, è tutto.",
]
TOOLS = [
    "Ciao Jarvis, come va oggi?",
    "Quanto fa 1234 per 56?",
    "Raccontami una curiosità sul mare.",
    "Metti un timer di 10 minuti per la pasta.",
    "Perché il cielo è azzurro?",
    "Quanti timer ho attivi?",
    "Che giorno è oggi?",
    "Annulla il timer della pasta.",
    "Dammi un consiglio per dormire meglio.",
    "Grazie, è tutto.",
]


async def run(cfg: JarvisConfig, prompts: list[str]) -> list[tuple[str, int, int, int]]:
    app = build_app(cfg)
    first: list[float] = []
    calls: list[str] = []

    async def on(ev: Event) -> None:
        if isinstance(ev, AssistantTextDelta) and not first:
            first.append(time.monotonic())
        elif isinstance(ev, ToolCallRequested):
            calls.append(ev.tool)

    app.bus.subscribe(AssistantTextDelta, on)
    app.bus.subscribe(ToolCallRequested, on)
    app.bus.subscribe(AssistantMessage, on)
    await app.context.warm_up()
    rows = []
    for text in prompts:
        first.clear()
        calls.clear()
        t0 = time.monotonic()
        await app.orchestrator.submit(text)
        await app.orchestrator.wait_idle()
        await asyncio.sleep(0.05)
        end = time.monotonic()
        ttft = int(((first[0] if first else end) - t0) * 1000)
        rows.append((text, ttft, int((end - t0) * 1000), len(calls)))
    await app.aclose()
    return rows


def render(rows: list[tuple[str, int, int, int]], title: str) -> str:
    lines = [
        f"## {title}",
        "",
        "| # | Richiesta | Strumenti | TTFT ms | Turno ms |",
        "|---|---|---|---|---|",
    ]
    lines += [f"| {i} | {t} | {c} | {f} | {d} |" for i, (t, f, d, c) in enumerate(rows, 1)]
    ttfts = [f for _, f, _, c in rows if c == 0]
    if ttfts:
        lines += [
            "",
            f"TTFT turni senza strumenti: mediana {statistics.median(ttfts):.0f} ms, "
            f"ultimo {ttfts[-1]} ms, massimo {max(ttfts)} ms.",
        ]
    return "\n".join(lines) + "\n"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--turns", type=int, default=10)
    ap.add_argument("--tools", action="store_true", help="conversazione mista con strumenti")
    ap.add_argument("--out", type=Path)
    ns = ap.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        cfg = load()
        sec = cfg.security.model_copy(update={"audit_db_path": Path(tmp) / "audit.sqlite"})
        cfg = cfg.model_copy(update={"security": sec})
        prompts = (TOOLS if ns.tools else CHAT)[: ns.turns]
        rows = asyncio.run(run(cfg, prompts))
    text = render(
        rows, f"{'Misto con strumenti' if ns.tools else 'Solo conversazione'} · {cfg.llm.model}"
    )
    print(text)
    if ns.out:
        with ns.out.open("a", encoding="utf-8") as fh:
            fh.write(text + "\n")


if __name__ == "__main__":
    main()
