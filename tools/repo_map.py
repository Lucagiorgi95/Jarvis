#!/usr/bin/env python3
"""Genera docs/ai/REPO_MAP.md: mappa compatta dei simboli pubblici del pacchetto.

Uso:
    python tools/repo_map.py [--root jarvis] [--extra hud/src] [--out docs/ai/REPO_MAP.md]
                             [--max-tokens 4000]

Perche': l'IA si orienta leggendo questa mappa (pochi k token) invece di aprire il codice.
Una riga per file, firme pubbliche, avvisi su file troppo lunghi e schede README mancanti.
Se la mappa supera il budget, riduce il dettaglio per livelli (argomenti -> metodi -> file).
"""

from __future__ import annotations

import argparse
import ast
import datetime as dt
import pathlib
import sys

CHARS_PER_TOKEN = 3.3
MAX_FILE_LINES = 400
SKIP_DIRS = {"__pycache__", ".venv", "node_modules", "dist", "build", ".mypy_cache"}
EXTRA_SUFFIXES = {".ts", ".tsx", ".js", ".jsx", ".css"}


def _first_line(doc: str | None) -> str:
    if not doc:
        return ""
    return doc.strip().splitlines()[0][:100]


def _signature(fn: ast.FunctionDef | ast.AsyncFunctionDef, detail: int) -> str:
    prefix = "async " if isinstance(fn, ast.AsyncFunctionDef) else ""
    if detail >= 2:
        fargs = fn.args
        if fargs.args and fargs.args[0].arg in ("self", "cls"):
            fargs = ast.arguments(
                posonlyargs=fargs.posonlyargs,
                args=fargs.args[1:],
                vararg=fargs.vararg,
                kwonlyargs=fargs.kwonlyargs,
                kw_defaults=fargs.kw_defaults,
                kwarg=fargs.kwarg,
                defaults=fargs.defaults[-len(fargs.args[1:]) :] if fargs.args[1:] else [],
            )
        args = ast.unparse(fargs)
        if len(args) > 90:
            args = args[:87] + "..."
        ret = f" -> {ast.unparse(fn.returns)}" if fn.returns is not None else ""
        return f"{prefix}{fn.name}({args}){ret}"
    names = [a.arg for a in fn.args.args if a.arg not in ("self", "cls")]
    return f"{prefix}{fn.name}({', '.join(names)})"


def _public(name: str) -> bool:
    return not name.startswith("_") or name == "__init__"


def describe_py(path: pathlib.Path, rel: str, detail: int) -> list[str]:
    source = path.read_text(encoding="utf-8", errors="replace")
    n_lines = source.count("\n") + 1
    warn = " ⚠️ >400 righe" if n_lines > MAX_FILE_LINES else ""
    try:
        tree = ast.parse(source)
    except SyntaxError as exc:
        return [f"- `{rel}` ({n_lines}) ❌ errore di sintassi: {exc.msg}"]
    doc = _first_line(ast.get_docstring(tree))
    lines = [f"- `{rel}` ({n_lines}){warn}" + (f" — {doc}" if doc else "")]
    if detail == 0:
        return lines
    for node in tree.body:
        if isinstance(node, ast.ClassDef) and _public(node.name):
            bases = ", ".join(ast.unparse(b) for b in node.bases)
            head = f"class {node.name}" + (f"({bases})" if bases else "")
            if detail >= 1:
                methods = [
                    _signature(m, detail)
                    for m in node.body
                    if isinstance(m, (ast.FunctionDef, ast.AsyncFunctionDef))
                    and _public(m.name)
                    and m.name != "__init__"
                ]
                if methods:
                    head += ": " + "; ".join(methods)
            lines.append(f"  - {head}")
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and _public(node.name):
            lines.append(f"  - {_signature(node, detail)}")
    return lines


def iter_files(root: pathlib.Path, suffixes: set[str]) -> list[pathlib.Path]:
    out = []
    for p in sorted(root.rglob("*")):
        if p.is_file() and p.suffix in suffixes and not (SKIP_DIRS & set(p.parts)):
            out.append(p)
    return out


def build(repo: pathlib.Path, root: str, extras: list[str], detail: int) -> str:
    stamp = dt.datetime.now().strftime("%Y-%m-%d %H:%M")
    parts = [
        "# REPO MAP",
        f"> Generato da `tools/repo_map.py` il {stamp} (dettaglio {detail}). "
        "Non modificare a mano.",
        "> Formato: `file` (righe) — docstring; sotto, simboli pubblici.",
        "",
    ]
    base = repo / root
    if not base.exists():
        parts.append(f"_Cartella `{root}/` non trovata._")
    else:
        packages = sorted({p.parent for p in iter_files(base, {".py"})})
        for pkg in packages:
            rel_pkg = pkg.relative_to(repo).as_posix()
            has_readme = (pkg / "README.md").exists()
            badge = "" if has_readme else "  ❌ manca README.md (scheda modulo)"
            parts.append(f"## {rel_pkg}/{badge}")
            for f in sorted(pkg.glob("*.py")):
                parts.extend(describe_py(f, f.relative_to(repo).as_posix(), detail))
            parts.append("")
    for extra in extras:
        ebase = repo / extra
        if not ebase.exists():
            continue
        parts.append(f"## {extra}/ (file non Python)")
        for f in iter_files(ebase, EXTRA_SUFFIXES):
            n = f.read_text(encoding="utf-8", errors="replace").count("\n") + 1
            warn = " ⚠️ >400 righe" if n > MAX_FILE_LINES else ""
            parts.append(f"- `{f.relative_to(repo).as_posix()}` ({n}){warn}")
        parts.append("")
    return "\n".join(parts) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--root", default="jarvis")
    ap.add_argument("--extra", action="append", default=None, help="cartelle non Python")
    ap.add_argument("--out", default="docs/ai/REPO_MAP.md")
    ap.add_argument("--max-tokens", type=int, default=4000)
    ap.add_argument("--repo", default=".")
    ns = ap.parse_args()
    repo = pathlib.Path(ns.repo).resolve()
    extras = ns.extra if ns.extra is not None else ["hud/src"]
    text = ""
    for detail in (2, 1, 0):
        text = build(repo, ns.root, extras, detail)
        if len(text) / CHARS_PER_TOKEN <= ns.max_tokens:
            break
    out = repo / ns.out
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8")
    tokens = round(len(text) / CHARS_PER_TOKEN)
    over = " (OLTRE il budget anche al dettaglio minimo!)" if tokens > ns.max_tokens else ""
    print(f"REPO_MAP: {out.relative_to(repo)} ~{tokens} token{over}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
