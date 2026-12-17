"""Spike T-005: affidabilità del tool calling in italiano (nativo e fallback JSON).

Uso: uv run python -m bench.tool_calls --models m1[,m2] [--out file.md]
20 richieste, 5 strumenti finti + "nessuno strumento" per la chiacchiera.
Misura: risposta valida, strumento corretto, argomenti corretti.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

import httpx

from bench.common import fmt, stream_chat, table


def _fn(name: str, desc: str, props: dict[str, Any] | None = None) -> dict[str, Any]:
    params = {"type": "object", "properties": props or {}, "required": list(props or {})}
    return {
        "type": "function",
        "function": {"name": name, "description": desc, "parameters": params},
    }


TOOLS = [
    _fn("get_time", "Restituisce data e ora correnti."),
    _fn("set_timer", "Avvia un timer.", {"minutes": {"type": "integer", "description": "minuti"}}),
    _fn("light_on", "Accende la luce di una stanza.", {"room": {"type": "string"}}),
    _fn("search_memory", "Cerca nei ricordi dell'utente.", {"query": {"type": "string"}}),
    _fn("get_weather", "Previsioni meteo per una città.", {"city": {"type": "string"}}),
]
# (richiesta, strumento atteso o None, argomento atteso: chiave e valore/sottostringa)
CASES: list[tuple[str, str | None, tuple[str, Any] | None]] = [
    ("Che ore sono?", "get_time", None),
    ("Mi dici l'ora, per favore?", "get_time", None),
    ("Che giorno è oggi?", "get_time", None),
    ("Imposta un timer di 10 minuti", "set_timer", ("minutes", 10)),
    ("Timer di mezz'ora per la pasta", "set_timer", ("minutes", 30)),
    ("Fammi partire un conto alla rovescia di 3 minuti", "set_timer", ("minutes", 3)),
    ("Accendi la luce in cucina", "light_on", ("room", "cucina")),
    ("Puoi accendere le luci del soggiorno?", "light_on", ("room", "soggiorno")),
    ("Luce in camera da letto, grazie", "light_on", ("room", "camera")),
    ("Ti ricordi come si chiama il mio dentista?", "search_memory", ("query", "dentista")),
    ("Cosa ti avevo detto sul regalo per Marta?", "search_memory", ("query", "regalo")),
    (
        "Quando scade la mia assicurazione? Te l'avevo detto",
        "search_memory",
        ("query", "assicurazione"),
    ),
    ("Che tempo fa a Milano?", "get_weather", ("city", "milano")),
    ("Domani piove a Torino?", "get_weather", ("city", "torino")),
    ("Com'è il meteo a Napoli oggi?", "get_weather", ("city", "napoli")),
    ("Ciao Jarvis, come stai?", None, None),
    ("Raccontami una barzelletta", None, None),
    ("Grazie mille", None, None),
    ("Chi ha scritto la Divina Commedia?", None, None),
    ("Buonanotte", None, None),
]
SYSTEM = "Sei Jarvis, assistente vocale italiano. Usa uno strumento solo se serve davvero."
JSON_SYSTEM = (
    SYSTEM + " Rispondi SOLO con un oggetto JSON su una riga: "
    '{"tool": "<nome>", "args": {...}} per usare uno strumento, oppure '
    '{"tool": null, "reply": "<risposta>"} se non serve. Strumenti disponibili:\n'
    + "\n".join(json.dumps(t["function"], ensure_ascii=False) for t in TOOLS)
)


def _args_ok(args: dict[str, Any], expected: tuple[str, Any] | None) -> bool:
    if expected is None:
        return True
    key, want = expected
    got = args.get(key)
    if isinstance(want, int):
        try:
            return int(str(got)) == want
        except ValueError:
            return False
    return isinstance(got, str) and want in got.lower()


def _native(client: httpx.Client, model: str, text: str) -> tuple[bool, str | None, dict[str, Any]]:
    msgs = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": text}]
    res = stream_chat(client, model, msgs, tools=TOOLS, max_tokens=200)
    if not res.tool_calls:
        return True, None, {}
    call = res.tool_calls[0]
    try:
        return True, call["name"], json.loads(call["arguments"] or "{}")
    except json.JSONDecodeError:
        return False, call["name"], {}


def _json_mode(client: httpx.Client, model: str, text: str) -> tuple[bool, str | None, dict]:
    msgs = [{"role": "system", "content": JSON_SYSTEM}, {"role": "user", "content": text}]
    res = stream_chat(client, model, msgs, max_tokens=200)
    match = re.search(r"\{.*\}", res.text, re.DOTALL)
    try:
        data = json.loads(match.group(0)) if match else None
    except json.JSONDecodeError:
        data = None
    if not isinstance(data, dict) or "tool" not in data:
        return False, None, {}
    return True, data.get("tool"), data.get("args") or {}


def run(base_url: str, model: str) -> tuple[list[list[str]], list[str]]:
    rows, failures = [], []
    with httpx.Client(base_url=base_url, timeout=httpx.Timeout(300, connect=5)) as client:
        for mode, fn in (("nativo", _native), ("JSON", _json_mode)):
            valid = tool_ok = args_ok = 0
            for text, want_tool, want_args in CASES:
                ok, tool, args = fn(client, model, text)
                valid += ok
                right_tool = ok and tool == want_tool
                tool_ok += right_tool
                both = right_tool and _args_ok(args, want_args)
                args_ok += both
                if not both:
                    failures.append(f"{model} {mode}: {text!r} → {tool} {args}")
            n = len(CASES)
            rows.append(
                [
                    model,
                    mode,
                    f"{valid}/{n}",
                    f"{tool_ok}/{n}",
                    f"{args_ok}/{n}",
                    fmt(100 * args_ok / n) + "%",
                ]
            )
    return rows, failures


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--base-url", default="http://127.0.0.1:11434/v1")
    ap.add_argument("--models", required=True)
    ap.add_argument("--out", type=Path)
    ns = ap.parse_args()
    rows, failures = [], []
    for model in ns.models.split(","):
        r, f = run(ns.base_url, model)
        rows += r
        failures += f
    md = table(
        [
            "Modello",
            "Modalità",
            "Valide",
            "Strumento giusto",
            "Strumento + argomenti",
            "Accuratezza",
        ],
        rows,
    )
    print(md)
    print("\n".join(f"- {f}" for f in failures) or "- nessun errore")
    if ns.out:
        with ns.out.open("a", encoding="utf-8") as fh:
            fh.write(f"\n## Tool calling (20 richieste in italiano, thinking off)\n\n{md}\n")
            fh.write("\nErrori:\n" + ("\n".join(f"- {f}" for f in failures) or "- nessuno") + "\n")


if __name__ == "__main__":
    main()
