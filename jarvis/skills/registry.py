"""Registro delle skill: discovery dei moduli in `jarvis/skills/builtin`, validazione all'avvio.

Una skill è un modulo `jarvis/skills/builtin/<nome>.py` con `create(cfg, deps) -> Skill`; si attiva
aggiungendo `<nome>` a `skills.enabled` nella config, senza toccare il core (FR-TOOL-002).
"""

from __future__ import annotations

import importlib
import inspect
import pkgutil
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from datetime import datetime
from typing import cast

import structlog

from jarvis.core.bus import EventBus
from jarvis.core.config import JarvisConfig
from jarvis.core.contracts import Skill, ToolSpec
from jarvis.core.errors import ConfigError
from jarvis.skills import builtin
from jarvis.skills.schema import schema_errors

log = structlog.get_logger(__name__)


@dataclass(frozen=True)
class SkillDeps:
    """Servizi del core che una skill può usare: mai altri moduli (contratti v1)."""

    bus: EventBus | None = None  # avvisi fuori turno: SpeakRequest
    now: Callable[[], datetime] = field(default=lambda: datetime.now().astimezone())


SkillFactory = Callable[[JarvisConfig, SkillDeps], Skill]


class SkillRegistry:
    """Strumenti di tutte le skill attive, con nomi unici e schemi validi."""

    def __init__(self, skills: list[Skill]) -> None:
        self._by_tool: dict[str, tuple[Skill, ToolSpec]] = {}
        for skill in skills:
            for spec in skill.tools():
                if spec.name in self._by_tool:
                    owner = self._by_tool[spec.name][0].name
                    raise ConfigError(
                        f"strumento '{spec.name}' dichiarato da '{owner}' e '{skill.name}'",
                        key="skills.enabled",
                    )
                if errors := schema_errors(spec.parameters):
                    raise ConfigError(
                        f"schema di '{spec.name}' ({skill.name}) non valido: {'; '.join(errors)}",
                        key="skills.enabled",
                    )
                self._by_tool[spec.name] = (skill, spec)
        self.skills = list(skills)

    def tools(self) -> list[ToolSpec]:
        """Elenco stabile (ordine di registrazione): non cambia tra i turni (cache KV, ADR-004)."""
        return [spec for _, spec in self._by_tool.values()]

    def get(self, tool: str) -> tuple[Skill, ToolSpec] | None:
        return self._by_tool.get(tool)

    def __len__(self) -> int:
        return len(self._by_tool)

    async def aclose(self) -> None:
        """Ferma le attività delle skill (timer…), se ne hanno."""
        for skill in self.skills:
            close = getattr(skill, "aclose", None)
            if close is not None and inspect.iscoroutinefunction(close):
                await close()


def available() -> list[str]:
    """Nomi delle skill presenti in `jarvis/skills/builtin` (attive o no)."""
    return sorted(m.name for m in pkgutil.iter_modules(builtin.__path__) if not m.ispkg)


def load_registry(
    cfg: JarvisConfig, deps: SkillDeps | None = None, extra: Sequence[Skill] = ()
) -> SkillRegistry:
    """Importa e crea le skill in `skills.enabled`; errore chiaro se una non esiste.
    `extra`: skill già costruite (eval e test)."""
    known = available()
    skills: list[Skill] = []
    names = [*cfg.skills.enabled, *(["web"] if cfg.integrations.web.enabled else [])]
    for name in names:
        if name not in known:
            raise ConfigError(
                f"skill sconosciuta '{name}' (disponibili: {', '.join(known)})",
                key="skills.enabled",
            )
        module = importlib.import_module(f"{builtin.__name__}.{name}")
        factory = cast(SkillFactory, module.create)
        skills.append(factory(cfg, deps or SkillDeps()))
    registry = SkillRegistry([*skills, *extra])
    log.info("skills_loaded", skills=[s.name for s in skills], tools=len(registry))
    return registry
