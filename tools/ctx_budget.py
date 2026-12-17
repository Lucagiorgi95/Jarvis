#!/usr/bin/env python3
"""Controlla che la memoria di progetto e il codice rispettino i budget di contesto.

Uso:
    python tools/ctx_budget.py [--repo .] [--quiet]

Verifica:
  - token stimati dei file di bootstrap (AGENTS.md, PROJECT_BRIEF, STATUS, HANDOFF, ...)
    rispetto ai limiti di AGENTS.md §3;
  - costo totale del bootstrap di una sessione (deve restare <= 12k token);
  - file di codice oltre 400 righe e schede README di modulo oltre 50 righe.
Exit code 1 se un limite e' superato (cosi' `make check` fallisce).
La stima usa ~3.3 caratteri per token: prudente per italiano e codice.
"""

from __future__ import annotations

import argparse
import pathlib
import sys

CHARS_PER_TOKEN = 3.3
BOOT_BUDGET = 12_000
FILE_LIMITS = {
    "AGENTS.md": 4_000,
    "docs/ai/PROJECT_BRIEF.md": 1_500,
    "docs/ai/STATUS.md": 1_500,
    "docs/ai/HANDOFF.md": 1_000,
    "docs/ai/CONTRACTS.md": 3_000,
}
GLOB_LIMITS = {
    "docs/ai/roles/*.md": 800,
    "docs/ai/tasks/*.md": 1_000,
}
MAX_CODE_LINES = 400
MAX_README_LINES = 50
CODE_DIRS = ("jarvis", "hud/src", "tools", "evals", "bench", "scripts")
CODE_SUFFIXES = {".py", ".ts", ".tsx", ".js", ".jsx"}
SKIP = {"node_modules", ".venv", "__pycache__", "dist", "build"}


def tokens(path: pathlib.Path) -> int:
    return round(len(path.read_text(encoding="utf-8", errors="replace")) / CHARS_PER_TOKEN)


def main() -> int:
    # La console di Windows usa cp1252 e non stampa ✅/❌: forza UTF-8 (bug trovato in T-001).
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    ap.add_argument("--repo", default=".")
    ap.add_argument("--quiet", action="store_true", help="stampa solo problemi e totale")
    ns = ap.parse_args()
    repo = pathlib.Path(ns.repo).resolve()
    problems: list[str] = []
    rows: list[tuple[str, int, int]] = []

    for rel, limit in FILE_LIMITS.items():
        p = repo / rel
        if p.exists():
            rows.append((rel, tokens(p), limit))
        else:
            problems.append(f"manca {rel}")
    max_by_glob: dict[str, int] = {}
    for pattern, limit in GLOB_LIMITS.items():
        biggest = 0
        for p in sorted(repo.glob(pattern)):
            t = tokens(p)
            biggest = max(biggest, t)
            if t > limit:
                rows.append((p.relative_to(repo).as_posix(), t, limit))
        max_by_glob[pattern] = biggest

    boot = sum(
        t
        for rel, t, _ in rows
        if rel
        in ("AGENTS.md", "docs/ai/PROJECT_BRIEF.md", "docs/ai/STATUS.md", "docs/ai/HANDOFF.md")
    )
    boot += sum(max_by_glob.values())

    for rel, t, limit in rows:
        if t > limit:
            problems.append(f"{rel}: ~{t} token > limite {limit} (compatta o archivia)")

    for d in CODE_DIRS:
        base = repo / d
        if not base.exists():
            continue
        for p in base.rglob("*"):
            if not p.is_file() or SKIP & set(p.parts):
                continue
            rel = p.relative_to(repo).as_posix()
            if p.suffix in CODE_SUFFIXES:
                n = p.read_text(encoding="utf-8", errors="replace").count("\n") + 1
                if n > MAX_CODE_LINES:
                    problems.append(f"{rel}: {n} righe > {MAX_CODE_LINES} (spezza il modulo)")
            elif p.name == "README.md" and d == "jarvis":
                n = p.read_text(encoding="utf-8", errors="replace").count("\n") + 1
                if n > MAX_README_LINES:
                    problems.append(f"{rel}: {n} righe > {MAX_README_LINES} (scheda troppo lunga)")

    if boot > BOOT_BUDGET:
        problems.append(f"bootstrap di sessione ~{boot} token > {BOOT_BUDGET}")

    if not ns.quiet:
        print(f"{'File':<44} {'Token':>7} {'Limite':>7}")
        for rel, t, limit in rows:
            flag = "❌" if t > limit else "✅"
            print(f"{rel:<44} {t:>7} {limit:>7} {flag}")
    status = "✅" if boot <= BOOT_BUDGET else "❌"
    print(f"Bootstrap stimato di una sessione: ~{boot} / {BOOT_BUDGET} token {status}")
    for msg in problems:
        print(f"❌ {msg}")
    if not problems:
        print("ctx_budget: tutto entro i limiti")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
