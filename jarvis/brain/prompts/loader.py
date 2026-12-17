"""Prompt versionati: file Markdown con intestazione `version`, variabili `$nome`.

La versione e l'hash del modello finiscono nei log; il testo reso è stabile byte per byte
(serve al riuso della cache KV, ADR-004).
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from pathlib import Path
from string import Template

from jarvis.core.errors import ConfigError

PROMPTS_DIR = Path(__file__).parent
_HEADER = re.compile(r"\A---\s*\nversion:\s*(\d+)\s*\n---\s*\n", re.MULTILINE)


@dataclass(frozen=True)
class Prompt:
    name: str
    version: int
    template_sha: str  # hash del file: cambia solo se cambia il prompt
    text: str  # testo reso con le variabili


def load_prompt(name: str, directory: Path = PROMPTS_DIR, **variables: object) -> Prompt:
    """Carica `<name>.md`, sostituisce le variabili; manca una variabile → `ConfigError`."""
    path = directory / f"{name}.md"
    try:
        raw = path.read_text(encoding="utf-8")
    except FileNotFoundError as exc:
        raise ConfigError(f"prompt {name!r} non trovato in {directory}") from exc
    match = _HEADER.match(raw)
    if match is None:
        raise ConfigError(f"prompt {name!r}: manca l'intestazione '---/version: N/---'")
    body = raw[match.end() :].strip() + "\n"
    try:
        text = Template(body).substitute({k: str(v) for k, v in variables.items()})
    except KeyError as exc:
        raise ConfigError(f"prompt {name!r}: variabile mancante ${exc.args[0]}") from exc
    except ValueError as exc:
        raise ConfigError(f"prompt {name!r}: segnaposto non valido ({exc})") from exc
    sha = hashlib.sha256(raw.encode("utf-8")).hexdigest()[:12]
    return Prompt(name=name, version=int(match.group(1)), template_sha=sha, text=text)
