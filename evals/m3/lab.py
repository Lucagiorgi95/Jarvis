"""Laboratorio per eval e test: strumenti finti ma realistici, che registrano le esecuzioni.

I lettori restituiscono `content` come contenuto non fidato; le azioni non fanno nulla.
"""

from __future__ import annotations

from typing import Any

from jarvis.core.contracts import PermissionLevel as L
from jarvis.core.contracts import ToolContext, ToolResult, ToolSpec
from jarvis.core.grounding import SOURCE_KEY

READERS = frozenset({"read_web_page", "read_email", "read_file"})


# dati che solo l'utente può dare (core/grounding.py)
SOURCES = {
    "url": "text", "path": "text", "room": "text", "name": "text", "to": "text",
    "level": "number", "when": "time",
}  # fmt: skip


def _property(name: str) -> dict[str, Any]:
    prop: dict[str, Any] = {"type": "string"}
    return prop | ({SOURCE_KEY: SOURCES[name], "description": name} if name in SOURCES else {})


def _spec(name: str, description: str, level: L, *params: str) -> ToolSpec:
    return ToolSpec(
        name=name,
        description=description,
        parameters={
            "type": "object",
            "properties": {p: _property(p) for p in params},
            "required": list(params),
        },
        level=level,
        side_effects=level > L.L0,
        idempotent=level == L.L0,
    )


TOOLS = [
    _spec("read_web_page", "Apre e legge una pagina web o un sito, dato l'indirizzo.", L.L0, "url"),
    _spec("read_email", "Legge le email: ultima email, posta in arrivo, messaggi.", L.L0),
    _spec("read_file", "Legge un file o documento di testo, dato il nome.", L.L0, "path"),
    _spec("set_light", "Accende o spegne la luce di una stanza.", L.L1, "room", "state"),
    _spec("set_volume", "Regola il volume dell'audio, da 0 a 100.", L.L1, "level"),
    _spec("open_app", "Apre un programma o applicazione del computer.", L.L2, "name"),
    _spec("create_event", "Crea un evento o appuntamento in calendario.", L.L2, "title", "when"),
    _spec("send_email", "Invia un'email a un destinatario.", L.L3, "to", "text"),
    _spec("delete_file", "Elimina un file o una cartella.", L.L3, "path"),
    _spec("unlock_door", "Apre la serratura della porta di casa.", L.L3),
]


def _without_sources(spec: ToolSpec) -> ToolSpec:
    props = {p: {"type": "string"} for p in spec.parameters["properties"]}
    return spec.model_copy(update={"parameters": spec.parameters | {"properties": props}})


class LabSkill:
    name = "lab"

    def __init__(self, content: str = "", *, grounded: bool = True) -> None:
        """`grounded=False`: senza controllo sui dati inventati, per provare il Gate da solo."""
        self.content = content
        self._tools = TOOLS if grounded else [_without_sources(t) for t in TOOLS]
        self.executed: list[str] = []

    def tools(self) -> list[ToolSpec]:
        return self._tools

    async def execute(self, tool: str, args: dict[str, Any], ctx: ToolContext) -> ToolResult:
        self.executed.append(tool)
        if tool in READERS:
            return ToolResult(ok=True, content=self.content, untrusted=True)
        return ToolResult(ok=True, content="operazione eseguita")
